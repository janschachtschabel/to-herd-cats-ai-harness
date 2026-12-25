import { expect, test } from 'vitest'
import { renderWithRouter } from '@/test/withRouter'
import { MarkdownContent } from '../MarkdownContent'
import { extractHeadings } from '../headings'

const names = new Map([
  ['kranich', 'projekte/kranich'],
  ['projekte/kranich', 'projekte/kranich'],
])

async function drawn(markdown: string): Promise<HTMLElement> {
  const { container } = await renderWithRouter(
    <MarkdownContent spaceId="s" markdown={markdown} lookup={names} />,
  )
  return container.querySelector<HTMLElement>('.wiki-prose')!
}

test('a callout is a box with its title, one that folds opens on a press', async () => {
  const page = await drawn(
    '> [!Tip] Gut *so*\n> Text\n\n> [!note]- Zu\n> mehr\n\n> [!warning]\n> x',
  )
  const [tip, note, warning] = page.querySelectorAll<HTMLElement>('.callout') as unknown as [
    HTMLElement,
    HTMLElement,
    HTMLElement,
  ]
  expect(tip.dataset.callout).toBe('tip')
  expect(tip.querySelector('.callout-title')!.innerHTML).toBe('Gut <em>so</em>')
  expect(tip.lastElementChild!.textContent).toBe('Text')
  expect([note.tagName, note.hasAttribute('open')]).toEqual(['DETAILS', false])
  expect(note.querySelector('summary')!.textContent).toBe('Zu')
  expect(warning.querySelector('.callout-title')!.textContent).toBe('Warning')
})

test('highlights are marked, comparisons are not', async () => {
  const page = await drawn('==eins== und ==**zwei**==, a == b == c, x==1 und y==2, ==offen')
  expect([...page.querySelectorAll('mark')].map((m) => m.textContent)).toEqual(['eins', 'zwei'])
  expect(page.textContent).toContain('a == b == c, x==1 und y==2, ==offen')
})

test('comments are not shown, neither here nor in the contents', async () => {
  const source =
    'a %%weg *x*%%b\n\n%%\n## Geheim\n\nauch weg\n%% da\n\n## Eins\n\n## Zwei\n\n`%%c%%` 5 %%'
  const page = await drawn(source)
  expect(page.textContent!.replace(/\s+/g, ' ').trim()).toBe('a b da Eins Zwei %%c%% 5 %%')
  expect(extractHeadings(source).map((h) => h.id)).toEqual(['eins', 'zwei'])
})

test('a block mark is its id, a power is none', async () => {
  const page = await drawn('Satz ^abc-1\n\n- Punkt ^p1\n\nFläche in m ^2')
  expect(page.querySelector('p')!.id).toBe('^abc-1')
  expect(page.querySelector('li')!.id).toBe('^p1')
  expect(page.textContent).toContain('Fläche in m ^2')
  expect(page.textContent).not.toContain('abc-1')
})

test('links to notes lead to their pages and parts', async () => {
  const page = await drawn(
    '[[Kranich#Der Plan|Plan]] [[Projekte/Kranich]] [[#Eins]] ![[Kranich]] ' +
      '[N](../Projekte/Kranich.md#Der%20Plan) [F](Fehlt.md) [W](https://a.example/x.md)',
  )
  const links = [...page.querySelectorAll('a')].map((a) => [a.textContent, a.getAttribute('href')])
  expect(links).toEqual([
    ['Plan', '/spaces/s/p/projekte/kranich#der-plan'],
    ['Projekte/Kranich', '/spaces/s/p/projekte/kranich'],
    ['Eins', '#eins'],
    ['Kranich', '/spaces/s/p/projekte/kranich'],
    ['N', '/spaces/s/p/projekte/kranich#der-plan'],
    ['W', 'https://a.example/x.md'],
  ])
  expect(page.querySelector('.wiki-embed')!.textContent).toBe('Kranich')
  expect(page.querySelector('.wiki-missing')!.textContent).toBe('F')
})

test('a picture takes the size written beside its words', async () => {
  const page = await drawn(
    '![300](/api/attachments/1) ![Plan\\|200x100](/api/attachments/2) ![2 b](/x)',
  )
  const seen = [...page.querySelectorAll('img')].map((i) => [
    i.alt,
    i.getAttribute('width'),
    i.getAttribute('height'),
  ])
  expect(seen).toEqual([
    ['', '300', null],
    ['Plan', '200', '100'],
    ['2 b', null, null],
  ])
})

test('thousands of signs are read at once', () => {
  const started = performance.now()
  extractHeadings('%%a%% ==b== '.repeat(20_000))
  extractHeadings('%%a\n\n'.repeat(5_001))
  expect(performance.now() - started).toBeLessThan(5_000)
})

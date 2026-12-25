import { jsonToMarkdown } from '@collab/serialize.mjs'
import { render, screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { renderWithRouter } from '@/test/withRouter'
import { headingId } from './headingId'
import { extractHeadings, type Heading } from './headings'
import { MarkdownContent } from './MarkdownContent'
import { TableOfContents } from './PageNav'

const words = (heading: Heading) =>
  heading.parts.map((part) => (typeof part === 'string' ? part : `{${part.latex}}`)).join('')
const seen = (markdown: string, lookup?: Map<string, string>) =>
  extractHeadings(markdown, lookup).map((h) => [h.level, words(h), h.id])

test('heading ids are readable and stable', () => {
  expect(headingId('Über uns & Kontakt')).toBe('ueber-uns-kontakt')
})

test('headings outside code fences, in order; none of a quote or a list', () => {
  const md =
    '# Eins\n```\n# kein\n```\n> # Zitat\n\n- # Punkt\n\n## Zwei ##\ntext\n### Drei\n#### Vier'
  expect(seen(md)).toEqual([
    [1, 'Eins', 'eins'],
    [2, 'Zwei', 'zwei'],
    [3, 'Drei', 'drei'],
  ])
})

// Links made with 1.2.0 to a heading whose words are its own keep leading to it.
test('one id names one heading, the one that says it; the others get a number', () => {
  expect(seen('# Ziel\n# Ziel\n# Ziel 2\n# ✨\n# ✨').map((h) => h[2])).toEqual([
    'ziel',
    'ziel-3',
    'ziel-2',
    'section',
    'section-2',
  ])
  expect(seen('# ✨\n# Section\n# ![Logo](/api/x) Titel')).toEqual([
    [1, '✨', 'section-2'],
    [1, 'Section', 'section'],
    [1, 'Logo Titel', 'titel'],
  ])
})

test('a wiki link shows its title alone', () => {
  const lookup = new Map([['handbuch', 'handbuch']])
  expect(seen('## Siehe [[Handbuch]] und [mehr](https://a.example)', lookup)).toEqual([
    [2, 'Siehe Handbuch und mehr', 'siehe-handbuch-und-mehr'],
  ])
})

// Review of 1.3.0, B-4: the visual editor escapes signs, and the list showed the escapes.
test('after a visual save the list says and names what the page draws', async () => {
  const titles = [
    'Kosten [Entwurf]',
    'A & B <neu>',
    '10\u00a0% Rabatt',
    'Wert *',
    'Ziel #1',
    'Q&A: 5 * 3',
    'Name_',
    '~ 5 Tage ~',
    '@Anna',
    'Kosten [Entwurf]',
  ]
  const text = (value: string) => ({ type: 'text', text: value })
  const heading = (content: object[]) => ({ type: 'heading', attrs: { level: 2 }, content })
  const markdown = (jsonToMarkdown as (json: unknown) => string)({
    type: 'doc',
    content: [
      ...titles.map((title) => heading([text(title)])),
      heading([text('Fläche $'), { ...text('a^2'), marks: [{ type: 'code' }] }, text('$')]),
    ],
  })
  const headings = extractHeadings(markdown)
  expect(headings.map(words)).toEqual([...titles, 'Fläche {a^2}'])
  await renderWithRouter(
    <div data-testid="page">
      <MarkdownContent spaceId="s" markdown={markdown} />
    </div>,
  )
  const drawn = [...(await screen.findByTestId('page')).querySelectorAll('h2')]
  expect(drawn.map((h) => h.id)).toEqual(headings.map((h) => h.id))
  expect(new Set(drawn.map((h) => h.id)).size).toBe(drawn.length)
  expect(drawn.slice(0, -1).map((h) => h.textContent)).toEqual(titles)
})

test('the list draws a formula as the page does', async () => {
  render(<TableOfContents headings={extractHeadings('# Eins\n# Fläche $`a^2`$')} />)
  const link = within(screen.getByRole('navigation')).getAllByRole('link')[1]!
  expect(link).toHaveAttribute('href', '#flaeche-a-2')
  await waitFor(() => expect(link.querySelector('math')).not.toBeNull())
  expect(link.textContent).not.toMatch(/[$`]/)
})

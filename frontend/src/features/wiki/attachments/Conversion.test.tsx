import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Attachment, Schemas, SpaceRole } from '@/lib/api'
import { apiError, makeAttachment, makeMe, makePage, makeSpace, mockApi, page } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import { wikiAbilities } from '../abilities'
import { WikiContext } from '../WikiContext'
import { Attachments } from './Attachments'

type Conversion = Schemas['ConversionOut']

const at = '2026-12-18T10:00:00Z'
const queued: Conversion = {
  state: 'queued',
  error_code: null,
  truncated: false,
  converted_at: null,
  switched_off: false,
  version: 1,
}
const done: Conversion = { ...queued, state: 'done', converted_at: at, version: 2 }
const failed = (code: string): Conversion => ({ ...done, state: 'failed', error_code: code })

const wikiPage = makePage({ id: 'page-1', space_id: 'space-1' })

function setup(
  files: Attachment[],
  role: SpaceRole = 'editor',
  extra: Record<string, unknown> = {},
) {
  const space = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: role })
  const mocked = mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
    'GET /api/pages/:id/attachments': page(files),
    ...extra,
  })
  const view = renderWithRouter(
    <WikiContext.Provider
      value={{
        space,
        me: null,
        abilities: wikiAbilities(space, null),
        nodes: [],
        titles: new Map(),
        createPage: () => {},
        tagFilter: null,
        filterByTag: () => {},
        reviewFilter: false,
        filterByReview: () => {},
      }}
    >
      <Attachments page={wikiPage} />
    </WikiContext.Provider>,
  )
  return { mocked, view }
}

async function row(name: string) {
  const link = await screen.findByRole('link', { name })
  return link.closest('li') as HTMLElement
}

describe('the conversion of an attached file', () => {
  test('each state is said in words beside its sign; a file without one says nothing', async () => {
    setup([
      makeAttachment({ filename: 'bild.png', mime: 'image/png' }),
      makeAttachment({ filename: 'a.csv', mime: 'text/csv', conversion: queued }),
      makeAttachment({ filename: 'b.md', mime: 'text/markdown', conversion: done }),
      makeAttachment({
        filename: 'c.txt',
        mime: 'text/plain',
        conversion: { ...done, truncated: true },
      }),
    ])
    expect(within(await row('bild.png')).queryByText(/Markdown|Umwandlung/)).toBeNull()
    expect(within(await row('a.csv')).getByText('Text wird lesbar gemacht …')).toBeInTheDocument()
    expect(
      within(await row('b.md')).getByText('Text ist lesbar und durchsuchbar'),
    ).toBeInTheDocument()
    expect(
      within(await row('c.txt')).getByText('Text ist lesbar und durchsuchbar, aber gekürzt'),
    ).toBeInTheDocument()
  })

  test('a file that waits while the conversion is off says so, without a spinner', async () => {
    setup([
      makeAttachment({ filename: 'a.csv', mime: 'text/csv', conversion: queued }),
      makeAttachment({
        filename: 'b.pdf',
        mime: 'application/pdf',
        conversion: { ...queued, switched_off: true },
      }),
    ])
    const waiting = await row('b.pdf')
    expect(
      within(waiting).getByText(
        'Wartet: Die Umwandlung von PDF- und Office-Dateien ist ausgeschaltet.',
      ),
    ).toBeInTheDocument()
    expect(waiting.querySelector('[class*="animate-spin"]')).toBeNull()
    expect((await row('a.csv')).querySelector('[class*="animate-spin"]')).not.toBeNull()
  })

  test.each([
    ['conversion.too_large', 'Die Datei ist zu groß oder hat zu viele Seiten, um sie umzuwandeln.'],
    [
      'conversion.too_costly',
      'Die Umwandlung war zu aufwendig und wurde abgebrochen, oder die Datei ist beschädigt oder geschützt.',
    ],
    ['conversion.empty', 'Die Datei enthält keinen lesbaren Text.'],
    ['conversion.unavailable', 'Die Ablage der Dateien war nicht erreichbar.'],
  ])('a failure %s is worded by its code', async (code, words) => {
    setup([makeAttachment({ filename: 'x.html', mime: 'text/html', conversion: failed(code) })])
    const li = await row('x.html')
    expect(within(li).getByText('Umwandlung fehlgeschlagen')).toBeInTheDocument()
    expect(within(li).getByText(words)).toBeInTheDocument()
  })

  test('the preview is offered only when done and asks only once opened', async () => {
    const { mocked, view } = setup(
      [
        makeAttachment({ id: 'f-1', filename: 'b.md', conversion: done }),
        makeAttachment({ id: 'f-2', filename: 'a.csv', conversion: queued }),
      ],
      'viewer',
      { 'GET /api/attachments/:id/markdown': { ...done, markdown: '# Inhalt' } },
    )
    const { user } = await view
    const preview = within(await row('b.md')).getByRole('button', { name: 'Vorschau von b.md' })
    expect(within(await row('a.csv')).queryByRole('button', { name: /Vorschau/ })).toBeNull()
    expect(mocked.find('GET', '/api/attachments/f-1/markdown')).toEqual([])
    await user.click(preview)
    const dialog = await screen.findByRole('dialog', { name: 'Vorschau: b.md' })
    expect(await within(dialog).findByRole('heading', { name: 'Inhalt' })).toBeInTheDocument()
    await user.keyboard('{Escape}')
    await waitFor(() => expect(preview).toHaveFocus())
  })

  test('„Neu umwandeln“ only for a failed file and only with the page’s edit right', async () => {
    const file = makeAttachment({
      id: 'f-3',
      filename: 'c.txt',
      conversion: failed('conversion.empty'),
    })
    const viewer = setup([file], 'viewer')
    await viewer.view
    expect(within(await row('c.txt')).queryByRole('button', { name: /neu umwandeln/ })).toBeNull()
    ;(await viewer.view).unmount()

    const { mocked, view } = setup([file], 'editor', {
      'POST /api/attachments/:id/conversion': { ...file, conversion: queued },
    })
    const { user } = await view
    await user.click(
      within(await row('c.txt')).getByRole('button', { name: 'c.txt neu umwandeln' }),
    )
    await waitFor(() =>
      expect(mocked.find('POST', '/api/attachments/f-3/conversion')).toHaveLength(1),
    )
    expect(mocked.find('POST', '/api/attachments/f-3/conversion')[0]!.body).toEqual({ version: 2 })
    await waitFor(() => expect(mocked.find('GET', '/api/pages/page-1/attachments')).toHaveLength(2))
  })

  test('a refused retry is said in words and the list is read again', async () => {
    const file = makeAttachment({
      id: 'f-4',
      filename: 'd.txt',
      conversion: failed('conversion.empty'),
    })
    const { mocked, view } = setup([file], 'editor', {
      'POST /api/attachments/:id/conversion': apiError(
        409,
        'attachment.conversion_state',
        'state',
        { state: 'queued' },
      ),
    })
    const { user } = await view
    await user.click(
      within(await row('d.txt')).getByRole('button', { name: 'd.txt neu umwandeln' }),
    )
    expect(
      await screen.findByText('Nur eine fehlgeschlagene Umwandlung lässt sich neu anstoßen.'),
    ).toBeInTheDocument()
    await waitFor(() => expect(mocked.find('GET', '/api/pages/page-1/attachments')).toHaveLength(2))
  })

  test('„Als Seite anlegen“ only for a done file and a space where she makes pages', async () => {
    const file = makeAttachment({ filename: 'b.md', conversion: done })
    const viewer = setup([file], 'viewer')
    await viewer.view
    expect(within(await row('b.md')).queryByRole('button', { name: /Seite anlegen/ })).toBeNull()
    ;(await viewer.view).unmount()

    setup([file], 'editor')
    expect(
      await within(await row('b.md')).findByRole('button', { name: 'Aus b.md eine Seite anlegen' }),
    ).toBeInTheDocument()
  })

  test('the file’s own space is offered first even when the space list lacks it', async () => {
    const file = makeAttachment({ filename: 'b.md', conversion: done })
    const other = makeSpace({ id: 'space-2', name: 'Alle', my_role: 'editor' })
    const { view } = setup([file], 'editor', {
      'GET /api/spaces': page([other]),
      'GET /api/spaces/:id/pages/tree': page([]),
    })
    const { user } = await view
    await user.click(
      await within(await row('b.md')).findByRole('button', { name: 'Aus b.md eine Seite anlegen' }),
    )
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    const choice = within(dialog).getByLabelText('Bereich') as HTMLSelectElement
    expect(choice).toHaveValue('space-1')
    expect([...choice.options].map((option) => option.text)).toEqual(['Vertrieb', 'Alle'])
  })

  test('on a narrow screen the name has a line of its own; the rest wraps below (RA6-8)', async () => {
    setup([makeAttachment({ filename: 'ein recht langer dateiname.md', conversion: done })])
    const name = await screen.findByRole('link', { name: 'ein recht langer dateiname.md' })
    // Below `sm` (390 px) the name with its facts takes whole lines, so „Vorschau“ and
    // the icons never squeeze it; from `sm` on it shares the line while 16 rem are left.
    expect(name).toHaveClass('block', 'truncate')
    expect(name.parentElement).toHaveClass('min-w-0', 'basis-full', 'sm:flex-1', 'sm:basis-64')
    expect(name.parentElement).toHaveTextContent('Text ist lesbar und durchsuchbar')
  })
})

// Review M5 rest Task 6: proofs of RA6-2, RA6-3 and RA6-4. Each fails at 8befe53 and
// should pass after its fix.
import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeAttachment, makeMe, makePage, makeSpace, mockApi, page } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import { wikiAbilities } from '../abilities'
import { WikiContext } from '../WikiContext'
import { AsPageDialog } from './AsPageDialog'
import { Attachments } from './Attachments'

const done: Schemas['ConversionOut'] = {
  state: 'done',
  error_code: null,
  truncated: false,
  converted_at: '2026-12-18T10:00:00Z',
  switched_off: false,
  version: 2,
}
const space = makeSpace({ id: 'space-1', name: 'Vertrieb', my_role: 'editor' })
const holder = makePage({ id: 'page-1', space_id: 'space-1', title: 'Angebote', path: 'angebote' })

function list(extra: Record<string, unknown>) {
  const mocked = mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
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
      <Attachments page={holder} />
    </WikiContext.Provider>,
  )
  return { mocked, view }
}

describe('review M5 rest Task 6', () => {
  test('RA6-2: the parent the dialog shows is the parent it sends', async () => {
    // The space's tree cannot be read (or does not hold the file's page): the field
    // shows the top level, yet the file's page is sent as the parent.
    const file = makeAttachment({
      id: 'f-1',
      page_id: 'page-1',
      filename: 'a.csv',
      conversion: done,
    })
    const mocked = mockApi({
      'GET /api/spaces/space-1/pages/tree': apiError(503, 'storage.unavailable'),
      'POST /api/attachments/:id/page': {
        status: 201,
        body: { page: makePage({ id: 'p-new', space_id: 'space-1', path: 'a' }), truncated: false },
      },
    })
    const { user } = await renderWithRouter(
      <AsPageDialog
        attachment={file}
        page={holder}
        spaces={[space]}
        open
        onOpenChange={() => {}}
      />,
    )
    const dialog = await screen.findByRole('dialog', { name: 'Als Seite anlegen' })
    await waitFor(() =>
      expect(mocked.find('GET', '/api/spaces/space-1/pages/tree').length).toBeGreaterThan(0),
    )
    const shown = (within(dialog).getByLabelText('Elternseite') as HTMLSelectElement).value
    await user.click(within(dialog).getByRole('button', { name: 'Seite anlegen' }))
    await waitFor(() => expect(mocked.find('POST', '/api/attachments/f-1/page')).toHaveLength(1))
    const sent = mocked.find('POST', '/api/attachments/f-1/page')[0]!.body as {
      parent_id: string | null
    }
    expect(sent.parent_id ?? '').toBe(shown)
  })

  test('RA6-3: a retry’s version conflict is worded as the conversion’s, not the page’s', async () => {
    const file = makeAttachment({
      id: 'f-4',
      filename: 'd.txt',
      conversion: { ...done, state: 'failed', error_code: 'conversion.empty' },
    })
    const { view } = list({
      'GET /api/pages/:id/attachments': page([file]),
      'POST /api/attachments/:id/conversion': apiError(
        409,
        'attachment.conversion_version_conflict',
      ),
    })
    const { user } = await view
    const link = await screen.findByRole('link', { name: 'd.txt' })
    await user.click(
      within(link.closest('li') as HTMLElement).getByRole('button', {
        name: 'd.txt neu umwandeln',
      }),
    )
    expect(
      await screen.findByText('Die Umwandlung hat sich inzwischen geändert.', { exact: false }),
    ).toBeInTheDocument()
    expect(screen.queryByText(/Jemand hat die Seite inzwischen geändert/)).toBeNull()
  })

  test('RA6-4: a closed preview keeps nothing of the file’s text', async () => {
    const file = makeAttachment({ id: 'f-7', filename: 'n.md', conversion: done })
    const { view } = list({
      'GET /api/pages/:id/attachments': page([file]),
      'GET /api/attachments/:id/markdown': { ...done, markdown: 'Geheimer Absatz' },
    })
    const { user, queryClient } = await view
    await user.click(await screen.findByRole('button', { name: 'Vorschau von n.md' }))
    await screen.findByText('Geheimer Absatz')
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    await new Promise((resolve) => setTimeout(resolve, 50))
    const kept = queryClient
      .getQueryCache()
      .findAll({ queryKey: ['wiki', 'attachment-markdown'] })
      .map((query) => query.state.data)
      .filter(Boolean)
    expect(kept).toEqual([])
  })
})

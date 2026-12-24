import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { BudgetRow } from '@/features/ai/budgets/BudgetRow'
import { TicketTagsField } from '@/features/tickets/TicketTagsField'
import { TagsDialog } from '@/features/wiki/tags/TagsDialog'
import { WikiContext, type Wiki } from '@/features/wiki/WikiContext'
import type { Schemas } from '@/lib/api'
import { makeMe, makePage, makeSpace, makeTag, mockApi, page } from '@/test/api'
import { makeTicket } from '@/test/tickets'
import { arrives, guarded, Live, noop } from '@/test/liveRow'
import { renderWithRouter } from '@/test/withRouter'

// Forms whose field is a set (AU7-6's pattern elsewhere): what somebody else ticked or
// set meanwhile stays.

const RELOAD = 'Aktuelle Fassung laden'

describe('of a set only what was ticked here changes', () => {
  const tags = ['a', 'b', 'c'].map((id) => makeTag({ id, name: `Tag ${id}` }))

  test('a page’s tags', async () => {
    const space = makeSpace({ id: 'sp-1' })
    const opened = makePage({ id: 'p-1', space_id: 'sp-1', tags: ['a'], version: 1 })
    const api = mockApi({ 'GET /api/tags': page(tags), 'PUT /api/pages/p-1/tags': opened })
    const wiki = { space, abilities: { moderate: false } } as unknown as Wiki
    const { user } = await renderWithRouter(
      <WikiContext value={wiki}>
        <Live first={opened} form={(p) => <TagsDialog open page={p} onOpenChange={noop} />} />
      </WikiContext>,
    )
    await user.click(await screen.findByRole('checkbox', { name: 'Tag b' }))
    arrives({ ...opened, tags: ['c'], version: 2 })
    expect(screen.getByRole('checkbox', { name: 'Tag a' })).not.toBeChecked()
    expect(screen.getByRole('checkbox', { name: 'Tag c' })).toBeChecked()
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/pages/p-1/tags')).toHaveLength(1))
    expect(api.find('PUT', '/api/pages/p-1/tags')[0]!.body).toEqual({
      tag_ids: ['c', 'b'],
      version: 2,
    })
  })

  test('a ticket’s tags, after the conflict was reloaded', async () => {
    const opened = makeTicket({ number: 7, space_id: 'sp-1', tags: [tags[0]!], version: 1 })
    const fresh = { ...opened, tags: [tags[2]!], version: 2 }
    const api = mockApi({
      'GET /api/tags': page(tags),
      'GET /api/tickets/7': fresh,
      'PUT /api/tickets/7/tags': guarded(2, { ...fresh, version: 3 }),
    })
    const { user } = await renderWithRouter(<TicketTagsField editable ticket={opened} />)
    await user.click(await screen.findByRole('button', { name: 'Tags ändern' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(await within(dialog).findByRole('checkbox', { name: 'Tag b' }))
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await user.click(await within(dialog).findByRole('button', { name: RELOAD }))
    await waitFor(() =>
      expect(within(dialog).getByRole('checkbox', { name: 'Tag c' })).toBeChecked(),
    )
    await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PUT', '/api/tickets/7/tags')).toHaveLength(2))
    expect(api.find('PUT', '/api/tickets/7/tags').map((c) => c.body)).toEqual([
      { tag_ids: ['a', 'b'], version: 1 },
      { tag_ids: ['c', 'b'], version: 2 },
    ])
  })

  test('a budget’s limit nobody touched here keeps what somebody else set', async () => {
    const budget = {
      id: 'bu-1',
      scope: 'organisation',
      subject_id: null,
      name: null,
      tokens_per_day: 50000,
      cost_per_day: '5.00',
      today: { tokens: 0, cost: '0', unpriced_calls: 0, exhausted: false },
      version: 1,
    } as unknown as Schemas['BudgetOut']
    const fresh = { ...budget, cost_per_day: '9.00', version: 2 }
    const path = '/api/ai/budgets/organisation'
    const api = mockApi({
      'GET /api/auth/me': makeMe(['ai.manage']),
      'GET /api/ai/budgets': page([fresh]),
      [`PUT ${path}`]: guarded(2, fresh),
    })
    const { user } = await renderWithRouter(
      <ul>
        <BudgetRow budget={budget} />
      </ul>,
    )
    await user.click(await screen.findByRole('button', { name: 'Budget Organisation ändern' }))
    const tokens = await screen.findByLabelText('Tokens je Tag')
    await user.clear(tokens)
    await user.type(tokens, '80000')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await user.click(await screen.findByRole('button', { name: RELOAD }))
    expect(await screen.findByText(/geändert: Euro je Tag\. /)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(api.find('PUT', path)).toHaveLength(2))
    expect(api.find('PUT', path)[1]!.body).toEqual({
      tokens_per_day: 80000,
      cost_per_day: '9.00',
      version: 2,
    })
  })
})

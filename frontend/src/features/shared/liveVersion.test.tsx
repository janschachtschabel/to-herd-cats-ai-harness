import { act, screen, waitFor } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { AgentToolsForm } from '@/features/agents/admin/AgentToolsForm'
import { CopyTarget } from '@/features/calendars/accounts/CopyTarget'
import { SubscriptionDialog } from '@/features/calendars/subscriptions/SubscriptionDialog'
import { AccountRow } from '@/features/drive/accounts/AccountRow'
import { StatusRow } from '@/features/tickets/statuses/StatusRow'
import { RenamePageDialog } from '@/features/wiki/RenamePageDialog'
import type { Schemas } from '@/lib/api'
import { apiError, makePage, mockApi, page, type Call } from '@/test/api'
import { makeAccount, makeLink } from '@/test/calendarSync'
import { makeSubscription } from '@/test/calendars'
import { makeDriveAccount } from '@/test/drive'
import { arrives, guarded, Live, noop, versions } from '@/test/liveRow'
import { renderWithRouter } from '@/test/withRouter'

// The forms with one value (AU7-6's pattern elsewhere): what was typed goes at the
// version it was typed against, not at the one a refetch brought meanwhile.

const RELOAD = 'Aktuelle Fassung laden'

describe('one value goes at the version it was typed against', () => {
  test('a page title', async () => {
    const opened = makePage({ id: 'p-1', title: 'Alt', version: 1 })
    const fresh = { ...opened, title: 'Fremd', version: 2 }
    const path = '/api/pages/p-1'
    const api = mockApi({ [`PATCH ${path}`]: guarded(2, { ...fresh, title: 'Neu', version: 3 }) })
    const { user } = await renderWithRouter(
      <Live first={opened} form={(p) => <RenamePageDialog open page={p} onOpenChange={noop} />} />,
    )
    const title = await screen.findByLabelText('Titel')
    await user.clear(title)
    await user.type(title, 'Neu')
    arrives(fresh)
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await screen.findByRole('alert')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2]))
  })

  test('another change of the page does not hold the title up', async () => {
    const opened = makePage({ id: 'p-1', title: 'Alt', version: 1 })
    const path = '/api/pages/p-1'
    const api = mockApi({ [`PATCH ${path}`]: guarded(2, opened) })
    const { user } = await renderWithRouter(
      <Live first={opened} form={(p) => <RenamePageDialog open page={p} onOpenChange={noop} />} />,
    )
    await user.type(await screen.findByLabelText('Titel'), ' neu')
    arrives({ ...opened, version: 2 })
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([2]))
  })

  test('a status name; reloading keeps it, an untouched one follows', async () => {
    const opened: Schemas['StatusOut'] = {
      id: 'st-1',
      space_id: 'sp-1',
      name: 'Offen',
      category: 'open',
      position: 0,
      version: 1,
    } as Schemas['StatusOut']
    const fresh = { ...opened, name: 'Fremd', version: 2 }
    const path = '/api/ticket-statuses/st-1'
    const api = mockApi({ [`PATCH ${path}`]: guarded(2, { ...fresh, name: 'Neu', version: 3 }) })
    const { user } = await renderWithRouter(
      <Live
        first={opened}
        form={(s) => (
          <ul>
            <StatusRow status={s} others={[]} first last />
          </ul>
        )}
      />,
    )
    const field = () => screen.getByRole('textbox')
    await screen.findByRole('textbox')
    arrives({ ...opened, name: 'Zuerst' })
    expect(field()).toHaveValue('Zuerst')
    arrives(opened)
    await user.clear(field())
    await user.type(field(), 'Neu')
    arrives(fresh)
    expect(field()).toHaveValue('Neu')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await user.click(await screen.findByRole('button', { name: RELOAD }))
    expect(field()).toHaveValue('Neu')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2]))
  })

  test('the name of a Drive connection', async () => {
    const opened = makeDriveAccount({ id: 'da-1', label: 'Alt', version: 1 })
    const fresh = { ...opened, label: 'Fremd', version: 2 }
    const path = '/api/drive/accounts/da-1'
    const api = mockApi({ [`PATCH ${path}`]: guarded(2, { ...fresh, label: 'Neu', version: 3 }) })
    const { user } = await renderWithRouter(
      <Live
        first={opened}
        form={(a) => (
          <ul>
            <AccountRow account={a} manages reconnects />
          </ul>
        )}
      />,
    )
    await user.click(await screen.findByRole('button', { name: 'Umbenennen' }))
    const field = screen.getByRole('textbox')
    await user.clear(field)
    await user.type(field, 'Neu')
    arrives(fresh)
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await screen.findByText(/Jemand hat diesen Eintrag inzwischen geändert/)
    await user.click(screen.getByRole('button', { name: 'Speichern' }))
    await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2]))
  })

  test('the target for invitations', async () => {
    const opened = makeAccount({ id: 'acc-1', copy_link_id: null, version: 1 })
    const links = ['a', 'b'].map((id) => makeLink({ id, account_id: 'acc-1', remote_id: id }))
    const path = '/api/calendar/accounts/acc-1/copy-target'
    const api = mockApi({
      'GET /api/calendars': page([]),
      [`PUT ${path}`]: guarded(2, { ...opened, version: 3 }),
    })
    const { user } = await renderWithRouter(
      <Live first={opened} form={(a) => <CopyTarget syncing account={a} links={links} />} />,
    )
    await user.selectOptions(await screen.findByRole('combobox'), 'a')
    arrives({ ...opened, copy_link_id: 'b', version: 2 })
    await user.click(screen.getByRole('button', { name: 'Übernehmen' }))
    await screen.findByRole('status')
    await user.click(screen.getByRole('button', { name: 'Übernehmen' }))
    await waitFor(() => expect(versions(api.find('PUT', path))).toEqual([1, 2]))
  })

  test('a subscription’s new address, also after pausing it oneself', async () => {
    let row = makeSubscription({ id: 'sub-1', version: 1 })
    const path = '/api/calendar-subscriptions/sub-1'
    const list = '/api/spaces/space-team/calendar-subscriptions'
    const api = mockApi({
      [`GET ${list}`]: () => page([row]),
      [`PATCH ${path}`]: (call: Call) => {
        const body = call.body as Schemas['SubscriptionUpdate']
        if (body.version !== row.version) return apiError(409, 'subscription.version_conflict')
        const paused_at = body.paused ? '2026-11-18T08:00:00Z' : row.paused_at
        return (row = { ...row, paused_at, version: row.version + 1 })
      },
    })
    const { user, queryClient } = await renderWithRouter(
      <SubscriptionDialog
        open
        calendarId="cal-1"
        spaceId="space-team"
        label="Ferien"
        onOpenChange={noop}
      />,
    )
    await user.click(await screen.findByRole('button', { name: /Adresse/ }))
    await user.type(screen.getByRole('textbox'), 'https://neu.example/a.ics')
    await user.click(screen.getByRole('button', { name: /[Pp]aus/ }))
    await waitFor(() => expect(row.version).toBe(2))
    row = { ...row, host: 'fremd.example', version: 3 } // somebody else's address
    await act(() => queryClient.refetchQueries())
    await user.click(screen.getByRole('button', { name: 'Adresse speichern' }))
    await user.click(await screen.findByRole('button', { name: RELOAD }))
    expect(screen.getByRole('textbox')).toHaveValue('https://neu.example/a.ics')
    await user.click(screen.getByRole('button', { name: 'Adresse speichern' }))
    await waitFor(() => expect(versions(api.find('PATCH', path))).toEqual([1, 2, 3]))
  })

  test('an agent’s tool choices', async () => {
    const tool = (name: string, entry: 'confirm' | 'block' | null) => ({
      name,
      level: 1,
      effect: 'read' as const,
      default: 'allow' as const,
      entry,
      effective: entry ?? ('allow' as const),
    })
    const opened = {
      agent_id: 'ag-1',
      level: 2,
      max_level: 3,
      version: 1,
      tools: [tool('search', null), tool('read_page', null)],
    } as unknown as Schemas['AgentToolsOut']
    const fresh = {
      ...opened,
      tools: [tool('search', 'block'), tool('read_page', null)],
      version: 2,
    }
    const path = '/api/agents/ag-1/tools'
    const api = mockApi({ [`PUT ${path}`]: guarded(2, { ...fresh, version: 3 }) })
    const { user } = await renderWithRouter(
      <Live
        first={opened}
        form={(s) => <AgentToolsForm shown={s} onReload={() => arrives(fresh)} />}
      />,
    )
    await user.selectOptions((await screen.findAllByRole('combobox'))[0]!, 'confirm')
    arrives(fresh)
    await user.click(screen.getByRole('button', { name: 'Freigaben speichern' }))
    await user.click(await screen.findByRole('button', { name: RELOAD }))
    await user.click(screen.getByRole('button', { name: 'Freigaben speichern' }))
    await waitFor(() => expect(versions(api.find('PUT', path))).toEqual([1, 2]))
  })
})

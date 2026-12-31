import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const own = makeSpace({ id: 'space-1', name: 'Alice', kind: 'personal', my_role: 'admin' })
const start = makePage({ space_id: own.id, title: 'Start', slug: 'start', path: 'start' })
const carer = {
  agent_id: 'agent-1',
  name: 'Wiki-Pflege',
  active: true,
  mode: 'write',
  manageable: true,
  yours: true,
}

type Permissions = Parameters<typeof makeMe>[0]

async function menu(
  space = own,
  permissions: Permissions = ['ai.use', 'agent.create_personal'],
  care = {},
) {
  let now = { carer: null, obstacle: null, personal: true, ...care } as object
  const { calls } = mockApi({
    'GET /api/auth/me': makeMe(permissions),
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(start)]),
    'GET /api/spaces/:id/pages/by-path': start,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    'GET /api/spaces/:id/care': () => now,
    'POST /api/spaces/:id/care': () => (now = { carer, obstacle: null, personal: true }),
  })
  const { user } = await renderApp('/spaces/space-1')
  await user.click(await screen.findByRole('button', { name: 'Aktionen für diesen Bereich' }))
  return { user, calls }
}

async function dialog(...args: Parameters<typeof menu>) {
  const opened = await menu(...args)
  await opened.user.click(await screen.findByRole('menuitem', { name: 'Von KI pflegen lassen …' }))
  const shown = await screen.findByRole('dialog', { name: 'Wiki von KI pflegen lassen' })
  return { ...opened, shown }
}

describe('having AI keep a wiki', () => {
  test('sets it up with the way chosen and then says who keeps it', async () => {
    const { user, shown, calls } = await dialog()
    expect(await within(shown).findByRole('radio', { name: /Er schreibt selbst/ })).toBeChecked()
    await user.click(within(shown).getByRole('radio', { name: /Er macht Vorschläge/ }))
    await user.click(within(shown).getByRole('button', { name: 'Einrichten' }))
    expect(await within(shown).findByText('„Wiki-Pflege“ pflegt dieses Wiki.')).toBeVisible()
    expect(within(shown).getByRole('link', { name: 'KI-Mitarbeiter öffnen' })).toHaveAttribute(
      'href',
      '/my-agents/agent-1',
    )
    expect(calls.find((call) => call.method === 'POST')?.body).toEqual({ mode: 'propose' })
  })

  test('says that a shared space is opened to agents that write', async () => {
    const team = makeSpace({ id: 'space-1', name: 'Team', kind: 'team', my_role: 'admin' })
    const { user, shown } = await dialog(team, ['ai.use', 'agent.manage'], { personal: false })
    const text = /dürfen KI-Mitarbeiter dann selbst schreiben/
    expect(await within(shown).findByText(text)).toBeVisible()
    await user.click(within(shown).getByRole('radio', { name: /Er macht Vorschläge/ }))
    expect(within(shown).queryByText(text)).not.toBeInTheDocument()
  })

  test('says to whom it reports', async () => {
    const { shown } = await dialog(own, undefined, { carer: { ...carer, yours: false } })
    expect(await within(shown).findByText(/der Person, die ihn eingerichtet hat/)).toBeVisible()
    expect(within(shown).queryByText(/schreibt er dir/)).not.toBeInTheDocument()
  })

  test('says why it cannot be set up, and offers nothing then', async () => {
    const { shown } = await dialog(own, undefined, { obstacle: 'space_closed' })
    expect(await within(shown).findByText(/für dein KI-Modell gesperrt/)).toBeVisible()
    expect(within(shown).queryByRole('button', { name: 'Einrichten' })).not.toBeInTheDocument()
  })

  test('offers to set it up anew while the one before rests', async () => {
    const { shown } = await dialog(own, undefined, { carer: { ...carer, active: false } })
    expect(await within(shown).findByText(/arbeitet hier nicht mehr/)).toBeVisible()
    expect(within(shown).getByRole('button', { name: 'Einrichten' })).toBeEnabled()
  })

  test('is not offered to who may not make one', async () => {
    await menu(own, [])
    expect(await screen.findByRole('menuitem', { name: /Obsidian/ })).toBeVisible()
    expect(screen.queryByRole('menuitem', { name: /Von KI pflegen/ })).not.toBeInTheDocument()
  })
})

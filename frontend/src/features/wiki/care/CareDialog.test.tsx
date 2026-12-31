import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const own = makeSpace({
  id: 'space-1',
  name: 'Alice',
  kind: 'personal',
  my_role: 'admin',
  owner_user_id: 'me',
})
const sources = { id: 'page-q', title: 'Quellen' }
const rules = { id: 'page-r', title: 'Regeln der Wiki-Pflege' }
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
  let now = {
    carer: null,
    obstacle: null,
    personal: true,
    sources: null,
    rules: null,
    ...care,
  } as object
  const { calls } = mockApi({
    'GET /api/auth/me': makeMe(permissions, { id: 'me' }),
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(start)]),
    'GET /api/spaces/:id/pages/by-path': start,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    'GET /api/spaces/:id/care': () => now,
    'POST /api/spaces/:id/care': () =>
      (now = { carer, obstacle: null, personal: true, sources, rules }),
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
    expect(within(shown).getByRole('link', { name: 'Agenten öffnen' })).toHaveAttribute(
      'href',
      '/my-agents/agent-1',
    )
    expect(calls.find((call) => call.method === 'POST')?.body).toEqual({ mode: 'propose' })
  })

  test('says that a shared space is opened to agents that write', async () => {
    const team = makeSpace({ id: 'space-1', name: 'Team', kind: 'team', my_role: 'admin' })
    const { user, shown } = await dialog(team, ['ai.use', 'agent.manage'], { personal: false })
    const text = /dürfen Agenten dann selbst schreiben/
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

  test('names the pages as they are called here, as links', async () => {
    const { shown } = await dialog(own, undefined, {
      carer,
      sources: { ...sources, title: 'Sources' },
      rules,
    })
    expect(await within(shown).findByText(/auf der Seite „Sources“ ab/)).toBeVisible()
    expect(within(shown).getByRole('link', { name: 'Sources' })).toHaveAttribute(
      'href',
      '/go/page/page-q',
    )
    expect(within(shown).getByRole('link', { name: rules.title })).toBeVisible()
  })

  test('names no page that is not there', async () => {
    const { shown } = await dialog(own, undefined, { carer })
    expect(await within(shown).findByText(/auf der Seite für die Quellen ab/)).toBeVisible()
    expect(within(shown).queryByText(/„Quellen“/)).not.toBeInTheDocument()
  })

  test('says before it is set up what it may do with what others wrote', async () => {
    const { shown } = await dialog()
    const told = await within(shown).findByText(/in die Irre führen/)
    expect(told).toHaveTextContent(/höchstens Seiten, die er selbst angelegt hat/)
    expect(told).toHaveTextContent(/in den Versionen zurücknehmen/)
  })

  test('sends an admin who is no member to the members first', async () => {
    const team = makeSpace({ id: 'space-1', name: 'Team', kind: 'team', my_role: 'admin' })
    const { shown } = await dialog(team, ['ai.use', 'agent.manage'], {
      personal: false,
      obstacle: 'not_member',
    })
    expect(await within(shown).findByText(/Mitglied bist du nicht/)).toBeVisible()
    expect(within(shown).getByRole('link', { name: 'Zu den Mitgliedern' })).toHaveAttribute(
      'href',
      '/spaces/space-1/settings',
    )
  })

  test("is not offered in another person's own space", async () => {
    const theirs = { ...own, owner_user_id: 'someone-else' }
    await menu(theirs, ['ai.use', 'agent.create_personal', 'agent.manage'])
    expect(await screen.findByRole('menuitem', { name: /Obsidian exportieren/ })).toBeVisible()
    expect(screen.queryByRole('menuitem', { name: /Von KI pflegen/ })).not.toBeInTheDocument()
  })
})

describe('a wiki an AI keeps', () => {
  test('says so to everyone, and leads who may change it to the dialog', async () => {
    const { user } = await menu({ ...own, kept_by_ai: true }, undefined, { carer })
    await user.keyboard('{Escape}')
    expect(await screen.findByText('Eine KI pflegt dieses Wiki.')).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Wer und wie' }))
    expect(await screen.findByText('„Wiki-Pflege“ pflegt dieses Wiki.')).toBeVisible()
  })

  test('tells a reader without AI the bare fact', async () => {
    const team = makeSpace({ id: 'space-1', kind: 'team', my_role: 'viewer', kept_by_ai: true })
    await menu(team, [])
    expect(await screen.findByText('Eine KI pflegt dieses Wiki.')).toBeInTheDocument()
    expect(screen.queryByText('Wer und wie')).not.toBeInTheDocument()
  })

  test('says nothing where none does', async () => {
    await menu()
    expect(screen.queryByText('Eine KI pflegt dieses Wiki.')).not.toBeInTheDocument()
  })
})

import { screen, waitFor, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, makePage, makeSpace, mockApi, nodeOf, page } from '@/test/api'
import { renderApp } from '@/test/render'

const PATH = '/spaces/space-1/p/kranich'
const plan = makePage({ space_id: 'space-1', title: 'Plan', path: 'plan' })
const kranich = makePage({
  space_id: 'space-1',
  title: 'Kranich',
  path: 'kranich',
  properties: 'status: aktiv\nplan: "[[Plan|Der Plan]]"',
  property_list: [
    { name: 'status', values: ['aktiv'] },
    { name: 'plan', values: ['[[Plan|Der Plan]]', 'https://a.example/x', 'javascript:alert(1)'] },
    { name: 'leer', values: [] },
  ],
})

async function open(
  shown = kranich,
  role: 'editor' | 'viewer' = 'editor',
  more: object = {},
  at = PATH,
) {
  const space = makeSpace({ id: 'space-1', name: 'Handbuch', my_role: role })
  const { calls } = mockApi({
    'GET /api/auth/me': makeMe([]),
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([nodeOf(shown), nodeOf(plan)]),
    'GET /api/spaces/:id/pages/by-path': shown,
    'GET /api/pages/:id': shown,
    'GET /api/tags': page([]),
    'GET /api/pages/:id/attachments': page([]),
    ...more,
  })
  return { calls, ...(await renderApp(at)) }
}

test('the properties are listed, links lead on and nothing else does', async () => {
  await open()
  const list = await screen.findByRole('group', { name: 'Eigenschaften' })
  expect(within(list).getByText('status').nextElementSibling).toHaveTextContent('aktiv')
  expect(
    within(list)
      .getAllByRole('link')
      .map((a) => [a.textContent, a.getAttribute('href')]),
  ).toEqual([
    ['Der Plan', '/spaces/space-1/p/plan'],
    ['https://a.example/x', 'https://a.example/x'],
  ])
  expect(within(list).getByText('javascript:alert(1)')).toBeInTheDocument()
})

test('what is no YAML list is shown as written; without any there is nothing', async () => {
  await open({ ...kranich, properties: 'a: [', property_list: null })
  expect(await screen.findByText('a: [')).toBeInTheDocument()
})

test('a reader sees them and changes nothing', async () => {
  const { user } = await open(kranich, 'viewer')
  await screen.findByRole('group', { name: 'Eigenschaften' })
  await user.click(screen.getByRole('button', { name: 'Weitere Aktionen' }))
  expect(screen.queryByRole('menuitem', { name: 'Eigenschaften …' })).toBeNull()
})

test('a page without any offers none: they come with a note from Obsidian', async () => {
  const { user } = await open({ ...kranich, properties: '', property_list: [] })
  await user.click(await screen.findByRole('button', { name: 'Weitere Aktionen' }))
  expect(await screen.findByRole('menuitem', { name: /^Umbenennen/ })).toBeInTheDocument()
  expect(screen.queryByRole('menuitem', { name: 'Eigenschaften …' })).toBeNull()
})

test('an editor changes them at the version read', async () => {
  const { user, calls } = await open(kranich, 'editor', {
    'PUT /api/pages/:id/properties': { ...kranich, version: 2, property_list: [] },
  })
  await user.click(await screen.findByRole('button', { name: 'Weitere Aktionen' }))
  await user.click(await screen.findByRole('menuitem', { name: 'Eigenschaften …' }))
  const dialog = await screen.findByRole('dialog', { name: 'Eigenschaften' })
  expect(dialog).toHaveAccessibleDescription(/aus Obsidian/)
  const text = within(dialog).getByRole('textbox')
  expect(text).toHaveValue(kranich.properties)
  await user.clear(text)
  await user.type(text, 'status: fertig')
  await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  const sent = calls.find((c) => c.method === 'PUT')
  expect(sent?.body).toEqual({ properties: 'status: fertig', version: kranich.version })
})

test('a link into the middle of a page arrives there', async () => {
  const scrolled: string[] = []
  const was = Element.prototype.scrollIntoView
  Element.prototype.scrollIntoView = function () {
    scrolled.push(this.id)
  }
  try {
    await open({ ...kranich, content_md: '# Eins\n\n## Teil B' }, 'viewer', {}, `${PATH}#teil-b`)
    await waitFor(() => expect(scrolled).toContain('teil-b'))
  } finally {
    Element.prototype.scrollIntoView = was
  }
})

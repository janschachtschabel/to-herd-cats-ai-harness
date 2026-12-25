import { expect, test, vi } from 'vitest'
import { Api, type Answer, type Request } from './api'

const json = (body: unknown, status = 200, headers: Record<string, string> = {}): Answer => ({
  status,
  headers,
  text: JSON.stringify(body),
  bytes: new ArrayBuffer(0),
})
const entry = (path: string) => ({
  kind: 'note' as const,
  id: path,
  path,
  version: 1,
  size: null,
  sha256: null,
})
const page = (state: string, items: unknown[], next_cursor: string | null = null) =>
  json({ items, next_cursor, state })

function api(...answers: (Answer | Error)[]) {
  const asked: Request[] = []
  const wait = vi.fn(async () => {})
  const send = async (request: Request) => {
    asked.push(request)
    const answer = answers.shift()!
    if (answer instanceof Error) throw answer
    return answer
  }
  return { api: new Api('https://app.example/', 'herd_obs_x', send, wait), asked, wait }
}

test('the key goes in the header, never into the address', async () => {
  const made = api(
    json({ space: { id: 's', name: 'T' }, can_write: true, state: 'a', max_file_bytes: 1 }),
  )
  await made.api.vault()
  expect(made.asked[0]).toMatchObject({
    url: 'https://app.example/api/obsidian/vault',
    headers: { Authorization: 'Bearer herd_obs_x', 'X-Requested-With': 'obsidian' },
  })
  expect(made.asked[0]!.url).not.toContain('herd_obs')
})

test('a list that changes while it is read begins again', async () => {
  const made = api(
    page('1', [entry('A.md')], 'c'),
    page('2', [entry('C.md')]),
    page('2', [entry('B.md')], 'c'),
    page('2', [entry('C.md')]),
  )
  const found = await made.api.entries()
  expect(found.state).toBe('2')
  expect(found.items.map((e) => e.path)).toEqual(['B.md', 'C.md'])
  expect(made.asked[1]!.url).toContain('cursor=c')
})

test('told to wait, it waits and asks again', async () => {
  const made = api(json({}, 429, { 'retry-after': '7' }), json({ entry: entry('A.md'), text: 'x' }))
  await expect(made.api.read(entry('A.md'))).resolves.toMatchObject({ data: 'x' })
  expect(made.wait).toHaveBeenCalledWith(7000)
})

test('an error keeps its code; no connection and a stranger’s page are errors too', async () => {
  const refused = api(json({ error: { code: 'obsidian.key_invalid' } }, 401))
  await expect(refused.api.vault()).rejects.toMatchObject({
    status: 401,
    code: 'obsidian.key_invalid',
  })
  await expect(api(new Error('net')).api.vault()).rejects.toMatchObject({
    status: 0,
    code: 'offline',
  })
  const portal: Answer = { status: 200, headers: {}, text: '<html>', bytes: new ArrayBuffer(0) }
  await expect(api(portal).api.entries()).rejects.toMatchObject({ code: 'not_the_app' })
  await expect(api(json({ hello: 1 })).api.entries()).rejects.toMatchObject({ code: 'not_the_app' })
  await expect(api({ ...portal, status: 502 }).api.vault()).rejects.toMatchObject({
    code: 'http_502',
  })
})

test('writes name what they change', async () => {
  const made = api(json(entry('A.md')), json(entry('B.png')), json(entry('C.md')), json(null, 204))
  await made.api.write('note', 'A.md', 'x', { id: '1', version: 3 })
  await made.api.write('file', 'Ä b.png', new ArrayBuffer(2))
  await made.api.move('note', { id: '1', version: 4 }, 'C.md')
  await made.api.remove('file', { id: '9', version: 2 })
  expect(made.asked.map((r) => `${r.method} ${r.url.slice('https://app.example'.length)}`)).toEqual(
    [
      'PUT /api/obsidian/vault/notes',
      'PUT /api/obsidian/vault/files?path=%C3%84+b.png',
      'POST /api/obsidian/vault/notes/1/move',
      'DELETE /api/obsidian/vault/files/9?version=2',
    ],
  )
  expect(JSON.parse(made.asked[0]!.body as string)).toEqual({
    path: 'A.md',
    text: 'x',
    id: '1',
    version: 3,
  })
})

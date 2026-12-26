import { App, Notice } from 'obsidian'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { addressOf, connect } from './connect'
import { FakeRemote } from './fakes'
import HerdSync from './main'
import type { Remote } from './model'
import { Store } from './store'

const remote = { now: new FakeRemote() }
vi.mock('./api', () => ({
  Api: class {
    constructor() {
      return remote.now
    }
  },
}))

type Stub = App & { vault: { trashed: string[] }; store: Map<string, string> }
let app: Stub
let plugin: HerdSync
const typed = { address: 'app.example', key: ' herd_obs_x ', folder: '' }

beforeEach(async () => {
  remote.now = new FakeRemote()
  app = new (App as unknown as new () => Stub)()
  await connect(new Store(app), () => remote.now as Remote, typed)
  await remote.now.put('Plan/Idee.md', 'Idee')
  plugin = new HerdSync(app, {} as never)
  plugin.onload()
  await plugin.now()
})
afterEach(() => plugin.unload())

const text = async (path: string) => app.vault.read(app.vault.getFileByPath(path)!)

test('a connected space lies in a folder with its name; key and state in no file', async () => {
  expect(await text('Team/Plan/Idee.md')).toBe('Idee')
  expect([...app.store.keys()]).toEqual([
    'to-herd-cats-sync:connections',
    'to-herd-cats-sync:state:space',
  ])
})

test('renaming a folder here moves its notes there', async () => {
  const id = remote.now.at('Plan/Idee.md')!.id
  await app.vault.rename(app.vault.getFolderByPath('Team/Plan')!, 'Team/Ziel')
  await plugin.now()
  expect(remote.now.at('Ziel/Idee.md')!.id).toBe(id)
  expect(remote.now.paths()).toEqual(['Ziel/Idee.md'])
})

test('renaming the synced folder renames nothing there', async () => {
  await app.vault.rename(app.vault.getFolderByPath('Team')!, 'Arbeit')
  await plugin.now()
  expect(plugin.store.connections[0]!.folder).toBe('Arbeit')
  expect(remote.now.paths()).toEqual(['Plan/Idee.md'])
  expect(app.vault.getFolderByPath('Team')).toBeNull()
})

test('a move there moves here and leaves no empty folder', async () => {
  remote.now.relocate('Plan/Idee.md', 'Neu/Idee.md')
  await plugin.now()
  expect(await text('Team/Neu/Idee.md')).toBe('Idee')
  expect(app.vault.getFolderByPath('Team/Plan')).toBeNull()
  remote.now.log = []
  await plugin.now()
  expect(remote.now.log).toEqual(['vault'])
})

test('a restart goes on where the last run ended', async () => {
  await app.vault.modify(app.vault.getFileByPath('Team/Plan/Idee.md')!, 'neu')
  const again = new HerdSync(app, {} as never)
  again.onload()
  await again.now()
  expect(remote.now.at('Plan/Idee.md')!.data).toBe('neu')
  expect(again.standing.get('space')!.report!.conflicts).toEqual([])
  again.unload()
})

test('a key that ended is said once and then left alone', async () => {
  const { ApiError } = await import('./model')
  remote.now.before = () => {
    throw new ApiError(401, 'obsidian.key_invalid')
  }
  const shown = (Notice as unknown as { shown: string[] }).shown
  shown.length = 0
  await plugin.run(false)
  remote.now.log = []
  await plugin.run(false)
  expect(remote.now.log).toEqual([])
  expect(shown).toEqual([expect.stringContaining('Schlüssel gilt nicht')])
})

test('what cannot be a connection is refused', async () => {
  expect(addressOf('https://a.example/herd/')).toBe('https://a.example/herd')
  expect(addressOf('ftp://a.example')).toBeNull()
  expect(addressOf('')).toBeNull()
  const store = new Store(app)
  const api = () => remote.now as Remote
  expect(await connect(store, api, { ...typed, folder: '/' })).toBe('badFolder')
  expect(await connect(store, api, { ...typed, folder: '.obsidian' })).toBe('badFolder')
  store.connections[0]!.space = 'other'
  expect(await connect(store, api, { ...typed, folder: 'Team/Unter' })).toBe('folderTaken')
})

test('a folder that differs in upper and lower case alone is the one that is there', async () => {
  await app.vault.createFolder('Team/Leer')
  await remote.now.put('plan/Zwei.md', '2')
  await remote.now.put('leer/Drei.md', '3')
  await plugin.now()
  expect(await text('Team/Plan/Zwei.md')).toBe('2')
  expect(await text('Team/Leer/Drei.md')).toBe('3')
})

test('a rename while a run goes on is a move there, also with new text', async () => {
  const id = remote.now.at('Plan/Idee.md')!.id
  await app.vault.create('Team/Neu.md', 'neu')
  let once = true
  remote.now.before = (call) => {
    if (!once || call !== 'write Neu.md') return
    once = false
    const note = app.vault.getFileByPath('Team/Plan/Idee.md')!
    void app.vault.rename(note, 'Team/Plan/Gut.md').then(() => app.vault.modify(note, 'besser'))
  }
  await plugin.now()
  await plugin.now()
  expect(remote.now.at('Plan/Gut.md')).toMatchObject({ id, data: 'besser' })
  expect(remote.now.paths()).toEqual(['Neu.md', 'Plan/Gut.md'])
})

test('the synced folder renamed while a run goes on: nothing is lost or made twice', async () => {
  await app.vault.create('Team/Neu.md', 'neu')
  let once = true
  remote.now.before = (call) => {
    if (!once || call !== 'write Neu.md') return
    once = false
    void app.vault.rename(app.vault.getFolderByPath('Team')!, 'Arbeit')
  }
  await plugin.now()
  await plugin.now()
  expect(remote.now.paths()).toEqual(['Neu.md', 'Plan/Idee.md'])
  expect(app.vault.getFolderByPath('Team')).toBeNull()
  expect(plugin.standing.get('space')!.error).toBeUndefined()
})

test('a note deleted and another given its name: one page, and the app is heard', async () => {
  await remote.now.put('Plan/Neu.md', 'neu')
  await plugin.now()
  const { id } = remote.now.at('Plan/Neu.md')!
  await app.vault.delete(app.vault.getFileByPath('Team/Plan/Idee.md')!)
  await app.vault.rename(app.vault.getFileByPath('Team/Plan/Neu.md')!, 'Team/Plan/Idee.md')
  await plugin.now()
  expect(remote.now.paths()).toEqual(['Plan/Idee.md'])
  expect(remote.now.at('Plan/Idee.md')).toMatchObject({ id, data: 'neu' })
  await remote.now.put('Plan/Idee.md', 'neu, in der App')
  await plugin.now()
  expect(await text('Team/Plan/Idee.md')).toBe('neu, in der App')
})

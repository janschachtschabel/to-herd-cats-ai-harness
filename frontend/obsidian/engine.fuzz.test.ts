/** Random edits on two devices and in the app: what a person wrote is somewhere at the end,
 *  unless a person replaced or deleted it, and every page is synced. */

import { expect, test } from 'vitest'
import { sync } from './engine'
import { FakeLocal, FakeRemote } from './fakes'
import { follow } from './follow'
import { emptyState, type Data } from './model'

const HISTORIES = 500
const NAMES = [
  'A.md',
  'a.md',
  'B.md',
  'B 2.md',
  'C.md',
  'Dir/A.md',
  'Dir.md',
  'x.png',
  'X.png',
  'y.png',
  'A (Konflikt 2026-12-25 1712).md',
]
const isNote = (path: string) => path.endsWith('.md')
const alike = (path: string) => NAMES.filter((name) => isNote(name) === isNote(path))
const textOf = (data: Data) => (typeof data === 'string' ? data : new TextDecoder().decode(data))

function dice(seed: number) {
  let at = seed
  return () => {
    at = (at * 1103515245 + 12345) & 0x7fffffff
    return at / 0x7fffffff
  }
}

/** A device; `broken`: a name it cannot write now. */
class Device extends FakeLocal {
  state = emptyState()
  broken = ''

  override async write(path: string, data: Data, expected: string | null) {
    if (path === this.broken) throw new Error('refused')
    return super.write(path, data, expected)
  }

  override async rename(from: string, to: string) {
    if (to === this.broken) throw new Error('refused')
    return super.rename(from, to)
  }
}

async function play(seed: number, failing: boolean) {
  const roll = dice(seed)
  const pick = <T>(of: T[]) => of[Math.floor(roll() * of.length)]!
  const remote = new FakeRemote()
  const devices = [new Device(), new Device()]
  const live = new Set<string>() // the texts nobody replaced or deleted
  const log: string[] = []
  let count = 0

  const write = (path: string) => {
    const text = `T${(count += 1)}`
    live.add(text)
    return isNote(path) ? text : (new TextEncoder().encode(text).buffer as ArrayBuffer)
  }
  const run = async (device: Device) => {
    log.push(`sync ${devices.indexOf(device)}`)
    await sync(remote, device, device.state, {
      ask: async () => 'delete',
      now: () => new Date(2026, 11, 26, 3, count % 60),
      word: 'Konflikt',
    })
  }

  async function inTheApp(act: string) {
    const items = [...remote.items.values()]
    if (act === 'put' || !items.length) {
      const name = pick(NAMES)
      const there = remote.at(name)
      if (there) live.delete(textOf(there.data))
      log.push(`app put ${name}`)
      await remote.put(there?.path ?? name, write(name))
      return
    }
    const { path, data } = pick(items)
    if (act === 'drop') {
      live.delete(textOf(data))
      log.push(`app drop ${path}`)
      remote.drop(path)
      return
    }
    const to = pick(alike(path))
    if (remote.at(to)) return
    log.push(`app move ${path} ${to}`)
    remote.relocate(path, to)
  }

  async function onA(device: Device, act: string) {
    const which = devices.indexOf(device)
    if (act === 'put' || !device.files.size) {
      const name = pick(NAMES)
      if (device.files.has(name)) live.delete(textOf(device.text(name)!))
      log.push(`${which} put ${name}`)
      device.put(name, write(name))
      return
    }
    const path = pick(device.paths())
    if (act === 'drop') {
      live.delete(textOf(device.text(path)!))
      log.push(`${which} drop ${path}`)
      device.files.delete(path)
      return
    }
    const to = pick(alike(path))
    if (device.files.has(to)) return
    const watched = roll() < 0.7 // else Obsidian was closed
    log.push(`${which} move ${path} ${to}${watched ? '' : ' unseen'}`)
    device.files.set(to, device.files.get(path)!)
    device.files.delete(path)
    if (watched) follow(device.state.known, (at) => (at === path ? to : at))
  }

  for (let step = 0; step < 14; step += 1) {
    if (failing) for (const device of devices) device.broken = pick(NAMES)
    const side = pick([0, 1, 2])
    const act = pick(['put', 'put', 'move', 'drop'])
    if (side === 2) await inTheApp(act)
    else await onA(devices[side]!, act)
    if (roll() < 0.5) await run(pick(devices))
  }
  for (const device of devices) device.broken = ''
  for (let n = 0; n < 6; n += 1) for (const device of devices) await run(device)

  const kept = new Set([...remote.items.values()].map((entry) => textOf(entry.data)))
  for (const device of devices) for (const f of device.files.values()) kept.add(textOf(f.data))
  const twice = devices.some(({ state: { known } }) =>
    (['id', 'at'] as const).some((of) => new Set(known.map((k) => k[of])).size !== known.length),
  )
  const synced = devices.every(
    (device) =>
      device.state.known.length === remote.items.size &&
      device.state.known.every(
        (k) => textOf(device.text(k.at)!) === textOf(remote.items.get(k.id)!.data),
      ),
  )
  return { synced, lost: [...live].filter((text) => !kept.has(text)), twice, log }
}

test.each([false, true])(
  'nothing written is lost (names that cannot be written: %s)',
  async (failing) => {
    for (let seed = 1; seed <= HISTORIES; seed += 1) {
      const { synced, lost, twice, log } = await play(seed * 7919, failing)
      const found = { synced, lost, twice }
      const right = { synced: true, lost: [], twice: false }
      expect(found, `seed ${seed}\n${log.join('\n')}`).toEqual(right)
    }
  },
  60_000,
)

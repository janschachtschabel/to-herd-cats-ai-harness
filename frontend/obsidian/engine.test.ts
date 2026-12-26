import { beforeEach, describe, expect, test, vi } from 'vitest'
import { sync } from './engine'
import { FakeLocal, FakeRemote } from './fakes'
import { follow } from './follow'
import { ApiError, emptyState, type Answer, type State } from './model'
import { isConflictCopy } from './paths'

let remote: FakeRemote
let local: FakeLocal
let state: State
const now = new Date(2026, 11, 25, 17, 12)
const COPY = 'A (Konflikt 2026-12-25 1712).md'

const run = (answer: Answer = 'later') => {
  const ask = vi.fn(async () => answer)
  return sync(remote, local, state, { ask, now: () => now, word: 'Konflikt' }).then((report) => ({
    ...report,
    ask,
  }))
}
const bytes = (...n: number[]) => new Uint8Array(n).buffer
const renamed = (from: string, to: string) => {
  void local.rename(from, to)
  follow(state.known, (at) => (at === from ? to : at))
}

beforeEach(() => {
  remote = new FakeRemote()
  local = new FakeLocal()
  state = emptyState()
})

/** Both sides have these notes and agree. */
async function agreed(...paths: string[]) {
  for (const path of paths) await remote.put(path, `Text ${path}`)
  await run()
  remote.log = []
}

describe('both ways', () => {
  test('the first run brings each side what the other has', async () => {
    await remote.put('Projekt/Plan.md', 'Plan')
    await remote.put('Bild.png', bytes(1, 2))
    local.put('Idee.md', 'Idee')
    local.put('Ton.mp3', bytes(3))
    const report = await run()
    expect(local.paths()).toEqual(['Bild.png', 'Idee.md', 'Projekt/Plan.md', 'Ton.mp3'])
    expect(remote.paths()).toEqual(['Bild.png', 'Idee.md', 'Projekt/Plan.md', 'Ton.mp3'])
    expect(report).toMatchObject({ uploaded: 2, downloaded: 2, conflicts: [], waiting: false })
    // Files first, so that a note finds what it shows.
    expect(remote.log.indexOf('write Ton.mp3')).toBeLessThan(remote.log.indexOf('write Idee.md'))
  })

  test('nothing new: one question, no list, no file read', async () => {
    await agreed('A.md')
    local.reads = 0
    await run()
    expect(remote.log).toEqual(['vault'])
    expect(local.reads).toBe(0)
  })

  test('the same text on both sides is one note, no conflict', async () => {
    await remote.put('A.md', 'gleich')
    local.put('A.md', 'gleich')
    const report = await run()
    expect(report.conflicts).toEqual([])
    expect(state.known).toHaveLength(1)
  })

  test('a change goes over in either direction, and what was sent does not come back', async () => {
    await agreed('A.md', 'B.md')
    local.put('A.md', 'neu hier')
    await remote.put('B.md', 'neu dort')
    await run()
    expect(remote.at('A.md')!.data).toBe('neu hier')
    expect(local.text('B.md')).toBe('neu dort')
    remote.log = []
    await run()
    expect(remote.log.filter((c) => c.startsWith('read') || c.startsWith('write'))).toEqual([])
  })

  test('a version that rose with the same text writes nothing here', async () => {
    await agreed('A.md')
    remote.touch('A.md')
    const before = local.files.get('A.md')!.mtime
    await run()
    expect(local.files.get('A.md')!.mtime).toBe(before)
    local.put('A.md', 'weiter')
    remote.touch('A.md')
    const report = await run()
    expect(report.conflicts).toEqual([])
    expect(remote.at('A.md')!.data).toBe('weiter')
  })
})

describe('moves', () => {
  test('a rename here is a move there, its text not sent again', async () => {
    await agreed('A.md', 'Alt/B.md')
    renamed('A.md', 'Neu.md')
    renamed('Alt/B.md', 'Ordner/B.md')
    await run()
    expect(remote.paths()).toEqual(['Neu.md', 'Ordner/B.md'])
    expect(remote.log.filter((c) => /^(write|remove)/.test(c))).toEqual([])
  })

  test('a rename nobody saw (Obsidian was closed) is known by its content', async () => {
    await agreed('A.md')
    await local.rename('A.md', 'Neu.md')
    const id = remote.at('A.md')!.id
    await run()
    expect(remote.at('Neu.md')!.id).toBe(id)
  })

  test('a move there is a rename here; moved on both sides, the app wins', async () => {
    await agreed('A.md', 'B.md')
    remote.relocate('A.md', 'Ordner/A.md')
    remote.relocate('B.md', 'App.md')
    renamed('B.md', 'Hier.md')
    await run()
    expect(local.paths()).toEqual(['App.md', 'Ordner/A.md'])
    expect(remote.paths()).toEqual(['App.md', 'Ordner/A.md'])
  })

  test('moved here and changed there: both arrive', async () => {
    await agreed('A.md')
    renamed('A.md', 'Neu.md')
    await remote.put('A.md', 'neu dort')
    await run()
    expect(local.text('Neu.md')).toBe('neu dort')
    expect(remote.paths()).toEqual(['Neu.md'])
  })

  test('a note deleted and another given its name: the one page goes, the other moves', async () => {
    await agreed('Alt.md', 'Neu.md', 'C.md')
    const id = remote.at('Neu.md')!.id
    local.files.delete('Alt.md')
    renamed('Neu.md', 'Alt.md')
    await run()
    expect(remote.paths()).toEqual(['Alt.md', 'C.md'])
    expect(remote.at('Alt.md')).toMatchObject({ id, data: 'Text Neu.md' })
    await remote.put('Alt.md', 'neu dort')
    await run()
    expect(local.text('Alt.md')).toBe('neu dort')
  })

  test('… twice in a row, both are deleted', async () => {
    await agreed('A.md', 'B.md', 'C.md', 'D.md')
    for (const [gone, next] of [
      ['A.md', 'B.md'],
      ['A.md', 'C.md'],
    ] as const) {
      local.files.delete(gone)
      renamed(next, gone)
    }
    await run()
    expect(remote.paths()).toEqual(['A.md', 'D.md'])
    expect(remote.at('A.md')!.data).toBe('Text C.md')
  })

  test('… the deleted one changed in the app meanwhile: it comes back beside it', async () => {
    await agreed('Alt.md', 'Neu.md', 'C.md')
    await remote.put('Alt.md', 'neu dort')
    local.files.delete('Alt.md')
    renamed('Neu.md', 'Alt.md')
    await run()
    const texts = [...local.files.values()].map((f) => f.data).sort()
    expect(texts).toEqual(['Text C.md', 'Text Neu.md', 'neu dort'])
    await remote.put('Alt.md', 'weiter dort')
    await run()
    expect([...local.files.values()].map((f) => f.data)).toContain('weiter dort')
  })

  test('… and she may not delete: both stay, each its own page', async () => {
    await agreed('Alt.md', 'Neu.md', 'C.md')
    local.files.delete('Alt.md')
    renamed('Neu.md', 'Alt.md')
    remote.before = (call) => {
      if (call.startsWith('remove')) throw new ApiError(403, 'auth.permission_denied')
    }
    const report = await run()
    expect(report.refused).toContainEqual({ path: 'Alt.md', code: 'auth.permission_denied' })
    expect(remote.paths()).toEqual(['Alt.md', 'C.md', 'Neu.md'])
    await remote.put('Alt.md', 'alt dort')
    await remote.put('Neu.md', 'neu dort')
    await run()
    const texts = [...local.files.values()].map((f) => f.data).sort()
    expect(texts).toEqual(['Text C.md', 'alt dort', 'neu dort'])
  })

  test('two pages an earlier plugin took for one file: nothing goes, both are synced', async () => {
    await agreed('Alt.md', 'Neu.md', 'C.md')
    local.files.delete('Alt.md')
    await local.rename('Neu.md', 'Alt.md')
    for (const k of state.known) if (k.at === 'Neu.md') k.at = 'Alt.md'
    local.put('Alt.md', 'neu hier')
    await run()
    expect(remote.log.filter((c) => c.startsWith('remove'))).toEqual([])
    expect(remote.paths()).toEqual(['Alt.md', 'C.md', 'Neu.md'])
    expect(local.trashed).toEqual([])
    expect([...local.files.values()].map((f) => f.data)).toContain('neu hier')
    await remote.put('Alt.md', 'alt dort')
    await remote.put('Neu.md', 'neu dort')
    await run()
    expect([local.text('Alt.md'), local.text('Neu.md')]).toEqual(['alt dort', 'neu dort'])
  })

  test('two names that a file system takes for one do not overwrite each other', async () => {
    local.put('plan.md', 'hier')
    await remote.put('Plan.md', 'dort')
    const report = await run()
    expect(report.conflicts).toHaveLength(1)
    expect([...local.files.values()].map((f) => f.data).sort()).toEqual(['dort', 'hier'])
  })
})

describe('conflicts', () => {
  test('both changed: the app stays in place, ours lies beside it and stays here', async () => {
    await agreed('A.md')
    local.put('A.md', 'hier')
    await remote.put('A.md', 'dort')
    const report = await run()
    expect(report.conflicts).toEqual([COPY])
    expect(local.text('A.md')).toBe('dort')
    expect(local.text(COPY)).toBe('hier')
    await run()
    expect(remote.paths()).toEqual(['A.md'])
    expect(isConflictCopy(COPY)).toBe(true)
  })

  test('somebody types while the app’s text arrives: nothing typed is lost', async () => {
    await agreed('A.md')
    await remote.put('A.md', 'dort')
    let typed = false
    local.beforeWrite = (path) => {
      if (path === 'A.md' && !typed) {
        typed = true
        local.put('A.md', 'getippt')
      }
    }
    await run()
    expect(local.text(COPY)).toBe('getippt')
    expect(local.text('A.md')).toBe('dort')
  })

  test('changed there while we send: the next pass sees it as a conflict', async () => {
    await agreed('A.md')
    local.put('A.md', 'hier')
    let raced = false
    remote.before = (call) => {
      if (call === 'write A.md' && !raced) {
        raced = true
        const there = remote.at('A.md')!
        there.version += 1
        there.data = 'dort'
        there.sha256 = 'x'
      }
    }
    const report = await run()
    expect(report.conflicts).toEqual([COPY])
    expect(remote.at('A.md')!.data).toBe('dort')
  })
})

describe('deletions', () => {
  test('gone on one side goes on the other, into the trash here', async () => {
    await agreed('A.md', 'B.md', 'C.md', 'D.md', 'E.md')
    local.files.delete('A.md')
    remote.drop('B.md')
    const report = await run()
    expect(remote.paths()).toEqual(['C.md', 'D.md', 'E.md'])
    expect(local.trashed).toEqual(['B.md'])
    expect(report.deleted).toBe(2)
  })

  test('deleted on one side, changed on the other: the change stays', async () => {
    await agreed('A.md', 'B.md')
    local.files.delete('A.md')
    await remote.put('A.md', 'neu dort')
    remote.drop('B.md')
    local.put('B.md', 'neu hier')
    await run()
    expect(local.text('A.md')).toBe('neu dort')
    expect(remote.at('B.md')!.data).toBe('neu hier')
  })

  const many = Array.from({ length: 12 }, (_, i) => `N${i}.md`)

  test('many at once: asked first, and until then nothing goes', async () => {
    await agreed(...many)
    local.files.clear()
    const report = await run('later')
    expect(report.ask).toHaveBeenCalledWith('there', 12, 12)
    expect(report.waiting).toBe(true)
    expect(remote.paths()).toHaveLength(12)
    await run('delete')
    expect(remote.paths()).toEqual([])
  })

  test('many at once, restored: they come back', async () => {
    await agreed(...many)
    for (const path of many) remote.drop(path)
    const report = await run('restore')
    expect(report.ask).toHaveBeenCalledWith('here', 12, 12)
    expect(remote.paths()).toHaveLength(12)
    expect(local.paths()).toHaveLength(12)
  })

  test('the folder itself gone or the app all empty is asked about, however few', async () => {
    await agreed('A.md')
    local.gone = true
    expect((await run('later')).waiting).toBe(true)
    local.gone = false
    remote.drop('A.md')
    expect((await run('later')).waiting).toBe(true)
    expect(local.paths()).toEqual(['A.md'])
  })

  test('the last note on purpose: one deleted here from a folder that is there', async () => {
    await agreed('A.md')
    local.files.delete('A.md')
    expect((await run('later')).waiting).toBe(false)
    expect(remote.paths()).toEqual([])
  })

  test('a failing connection deletes nothing', async () => {
    await agreed('A.md', 'B.md')
    for (const failing of ['vault', 'entries']) {
      local.put('A.md', failing)
      remote.before = (call) => {
        if (call === failing) throw new ApiError(0, 'offline')
      }
      await expect(run()).rejects.toMatchObject({ code: 'offline' })
    }
    remote.before = () => {
      throw new ApiError(403, 'obsidian.space_closed')
    }
    await expect(run()).rejects.toMatchObject({ code: 'obsidian.space_closed' })
    expect(local.paths()).toEqual(['A.md', 'B.md'])
    expect(local.trashed).toEqual([])
  })

  test('she may not delete there: it comes back', async () => {
    await agreed('A.md', 'B.md', 'C.md')
    local.files.delete('A.md')
    remote.before = (call) => {
      if (call.startsWith('remove')) throw new ApiError(403, 'auth.permission_denied')
    }
    const report = await run()
    expect(local.text('A.md')).toBe('Text A.md')
    expect(report.refused).toEqual([{ path: 'A.md', code: 'auth.permission_denied' }])
  })
})

describe('what does not go over', () => {
  test('hidden files and a file too large stay here', async () => {
    local.put('.obsidian/app.json', '{}')
    local.put('Film.mp4', new Uint8Array(2000).buffer)
    const report = await run()
    expect(remote.paths()).toEqual([])
    expect(report.refused).toEqual([{ path: 'Film.mp4', code: 'attachment.too_large' }])
  })

  test('a type the app refuses is sent once, and again after a change', async () => {
    local.put('x.exe', bytes(1))
    remote.before = (call) => {
      if (call === 'write x.exe') throw new ApiError(415, 'attachment.type_not_allowed')
    }
    await run()
    const again = await run()
    expect(again.refused).toEqual([{ path: 'x.exe', code: 'attachment.type_not_allowed' }])
    expect(remote.log.filter((c) => c === 'write x.exe')).toHaveLength(1)
    local.put('x.exe', bytes(2))
    await run()
    expect(remote.log.filter((c) => c === 'write x.exe')).toHaveLength(2)
  })

  test('a reader gets everything and sends nothing', async () => {
    remote.canWrite = false
    await agreed('A.md', 'B.md')
    local.put('A.md', 'hier')
    local.put('Neu.md', 'x')
    local.files.delete('B.md')
    const report = await run()
    expect(report.readOnly).toEqual(['A.md', 'Neu.md'])
    expect(local.text('A.md')).toBe('hier')
    expect(local.text('B.md')).toBe('Text B.md')
    expect(remote.log.filter((c) => /^(write|move|remove)/.test(c))).toEqual([])
  })

  test('an empty note that names a folder stays here, the folder is a page there', async () => {
    await remote.put('Projekt/Plan.md', 'x')
    local.put('Projekt.md', '')
    await run()
    expect(remote.paths()).toEqual(['Projekt/Plan.md'])
    expect(local.paths()).toEqual(['Projekt.md', 'Projekt/Plan.md'])
  })

  test('a note emptied beside its folder is not taken away here', async () => {
    await agreed('Projekt.md', 'Projekt/Plan.md')
    local.put('Projekt.md', '')
    remote.drop('Projekt.md')
    await run()
    expect(local.trashed).toEqual([])
    expect(remote.paths()).toEqual(['Projekt/Plan.md'])
  })
})

describe('what the review found', () => {
  test('no right to delete one note: the others still go over', async () => {
    await agreed('A.md', 'B.md')
    local.files.delete('A.md')
    local.put('B.md', 'neu')
    remote.before = (call) => {
      if (call.startsWith('remove')) throw new ApiError(403, 'auth.permission_denied')
    }
    const report = await run()
    expect(remote.at('B.md')!.data).toBe('neu')
    expect(report.refused).toEqual([{ path: 'A.md', code: 'auth.permission_denied' }])
  })

  test('a note and its picture deleted together both stay away', async () => {
    await remote.put('P/N.md', '![[a.png]]')
    await remote.put('P/a.png', bytes(1))
    await run()
    local.files.delete('P/N.md')
    local.files.delete('P/a.png')
    // The app hands the files of a deleted note on: their version rises.
    remote.before = (call) => {
      if (call === 'remove P/N.md' && remote.at('P/a.png')) remote.touch('P/a.png')
    }
    await run()
    expect(local.paths()).toEqual([])
    expect(remote.paths()).toEqual([])
  })

  test('a version that rises just before a deletion does not bring the file back', async () => {
    await agreed('A.md', 'B.md')
    local.files.delete('A.md')
    let once = true
    const remove = remote.remove.bind(remote)
    remote.remove = async (kind, at) => {
      if (once) remote.touch('A.md')
      once = false
      await remove(kind, at)
    }
    await run()
    expect(remote.paths()).toEqual(['B.md'])
    expect(local.paths()).toEqual(['B.md'])
  })

  test('a name the app holds for something unseen is said, and tried again after a change', async () => {
    await agreed('B.md')
    local.put('A.md', 'a')
    remote.before = (call) => {
      if (call === 'write A.md') throw new ApiError(409, 'vault.path_taken')
    }
    expect((await run()).refused).toEqual([{ path: 'A.md', code: 'vault.path_taken' }])
    remote.log = []
    expect((await run()).refused).toHaveLength(1)
    expect(remote.log).toEqual(['vault'])
    remote.before = () => {}
    remote.touch('B.md')
    expect((await run()).refused).toEqual([])
    expect(remote.paths()).toEqual(['A.md', 'B.md'])
  })

  test('renamed here to a name another note took there: said, both texts stay', async () => {
    await agreed('A.md')
    renamed('A.md', 'B.md')
    await remote.put('B.md', 'anders')
    const report = await run()
    expect(report.refused).toEqual([{ path: 'B.md', code: 'vault.path_taken' }])
    expect(local.paths()).toEqual(['B 2.md', 'B.md'])
    local.put('B.md', 'weiter')
    await run()
    expect(remote.at('A.md')!.data).toBe('weiter')
  })

  test('a text the app only writes another way is no conflict', async () => {
    await remote.put('A.md', 'tags: [a]')
    local.put('A.md', 'tags:  [a]')
    remote.sameText = (a, b) => a.replace(/ +/g, ' ') === b.replace(/ +/g, ' ')
    expect((await run()).conflicts).toEqual([])
    expect(local.text('A.md')).toBe('tags:  [a]')
    remote.log = []
    await run()
    expect(remote.log).toEqual(['vault'])
  })

  test('the app restored from a backup: nothing is deleted, no text is lost', async () => {
    await agreed('A.md')
    const backup = [...remote.items].map(([id, item]) => [id, { ...item }] as const)
    local.put('Neu.md', 'von heute')
    local.put('A.md', 'v2 hier')
    await run()
    remote.items = new Map(backup)
    remote.restored = 'r1'
    await remote.put('A.md', 'v2 dort') // the version is again the one we know
    const report = await run()
    expect(report.ask).not.toHaveBeenCalled()
    expect(local.trashed).toEqual([])
    expect(remote.at('Neu.md')!.data).toBe('von heute')
    expect(local.text('A.md')).toBe('v2 dort')
    expect(local.text(report.conflicts[0]!)).toBe('v2 hier')
  })

  test('a folder is spelled as it is here', async () => {
    local.put('Projekt/A.md', 'a')
    await run()
    await remote.put('projekt/B.md', 'b')
    await run()
    expect(local.paths()).toEqual(['Projekt/A.md', 'Projekt/B.md'])
    remote.log = []
    await run()
    expect(remote.log).toEqual(['vault'])
  })
})

describe('names', () => {
  test('a page called like a conflict copy stays in the app', async () => {
    await remote.put('A.md', 'a')
    await remote.put('A (Konflikt 2026-12-25 1712).md', 'what somebody else wrote')
    await run()
    await run()
    await run()
    expect(remote.paths()).toEqual(['A (Konflikt 2026-12-25 1712).md', 'A.md'])
  })

  test('two local files that differ in case only: neither is lost', async () => {
    await remote.put('A.md', 'app')
    local.put('A.md', 'app')
    local.put('a.md', 'another note')
    await run()
    await run()
    await local.trash('a.md')
    await run()
    expect(remote.paths()).toEqual(['A.md'])
    expect(local.text('A.md')).toBe('app')
    expect(state.known.map((k) => k.at)).toEqual(['A.md'])
  })

  test('two pages that swap titles in the app swap here too', async () => {
    await remote.put('A.md', 'a')
    await remote.put('B.md', 'b')
    await run()
    remote.relocate('A.md', 'x')
    remote.relocate('B.md', 'A.md')
    remote.relocate('x', 'B.md')
    await run()
    await run()
    expect(local.paths()).toEqual(['A.md', 'B.md'])
  })

  test('a file called like a conflict copy is not deleted for good', async () => {
    await remote.put('Bild (Konflikt 2026-12-25 1712).png', bytes(1))
    for (const name of ['A.md', 'B.md']) await remote.put(name, name)
    for (let n = 0; n < 3; n += 1) await run()
    expect(remote.paths()).toContain('Bild (Konflikt 2026-12-25 1712).png')
  })

  test('one name this system cannot write does not stop all others', async () => {
    await remote.put('a: b.png', bytes(1))
    await remote.put('Z.md', 'z')
    local.beforeWrite = (path) => {
      if (path.includes(':')) throw new Error('File name cannot contain any of: \\ / :')
    }
    const report = await run()
    expect(local.paths()).toEqual(['Z.md'])
    expect(report.failed).toEqual(['a: b.png'])
    local.beforeWrite = () => {} // tried again, though nothing changed in the app
    await run()
    expect(local.paths()).toEqual(['Z.md', 'a: b.png'])
  })

  test('a rename refused as taken is tried again once the name is free', async () => {
    await agreed('A.md')
    let hidden = true // something she may not see holds the name
    remote.before = (call) => {
      if (hidden && call === 'move B.md') throw new ApiError(409, 'vault.path_taken')
    }
    renamed('A.md', 'B.md')
    expect((await run()).refused).toEqual([{ path: 'B.md', code: 'vault.path_taken' }])
    local.put('B.md', 'changed') // its text goes over all the same
    await run()
    expect(remote.at('A.md')!.data).toBe('changed')
    remote.log = []
    await run()
    expect(remote.log).toEqual(['vault'])
    hidden = false
    await remote.put('C.md', 'the app has changed')
    expect((await run()).refused).toEqual([])
    expect(remote.paths()).toEqual(['B.md', 'C.md'])
  })

  test('a note renamed and written on during a run stays the same page', async () => {
    await agreed('A.md')
    const id = remote.at('A.md')!.id
    local.put('C.md', 'c')
    let seen = false
    remote.before = (call) => {
      if (seen || call !== 'write C.md') return
      seen = true
      void local.rename('A.md', 'B.md')
      local.put('B.md', 'a and more')
    }
    const catchUp = () => {
      if (seen) for (const k of state.known) if (k.at === 'A.md') k.at = 'B.md'
    }
    await sync(remote, local, state, {
      ask: async () => 'later',
      now: () => now,
      word: 'Konflikt',
      catchUp,
    })
    expect(remote.at('B.md')).toMatchObject({ id, data: 'a and more' })
    expect(remote.paths()).toEqual(['B.md', 'C.md'])
  })

  test('a copy of ours stays here until the app has a page so named', async () => {
    local.put(COPY, 'mine')
    await run()
    expect(remote.paths()).toEqual([])
    await remote.put(COPY, 'theirs')
    await run()
    expect(remote.at(COPY)!.data).toBe('theirs')
    expect(local.text(COPY)).toBe('theirs')
    expect([...local.files.values()].map((f) => f.data)).toContain('mine')
  })

  test('an app that never heard its answer: a cleaned name makes no second page', async () => {
    local.put('Was?.md', 'x')
    local.put('Was?.png', bytes(1))
    await remote.put('Was.md', 'x')
    await remote.put('Was.png', bytes(1))
    await run()
    await run()
    expect(remote.paths()).toEqual(['Was.md', 'Was.png'])
    expect(local.paths()).toEqual(['Was?.md', 'Was?.png'])
    local.put('Was?.md', 'y')
    await run()
    expect(remote.at('Was.md')!.data).toBe('y')
  })

  test('what this device cannot delete or rename is named and stays known', async () => {
    await agreed('A.md', 'B.md', 'C.md')
    const { trash, rename } = local
    local.trash = local.rename = async () => {
      throw new Error('EPERM')
    }
    remote.drop('A.md')
    remote.relocate('B.md', 'Neu.md')
    await remote.put('C.md', 'c')
    expect((await run()).failed.sort()).toEqual(['A.md', 'Neu.md'])
    expect(local.text('C.md')).toBe('c')
    expect(remote.paths()).toEqual(['C.md', 'Neu.md']) // A does not come back
    Object.assign(local, { trash, rename })
    await run()
    expect(local.paths()).toEqual(['C.md', 'Neu.md'])
  })

  test('a conflict this device cannot write leaves ours as it was, and one copy at most', async () => {
    await agreed('A.md')
    local.put('A.md', 'mine')
    await remote.put('A.md', 'theirs')
    local.beforeWrite = (path) => {
      if (path === 'A.md') throw new Error('ENOSPC')
    }
    await run()
    await run()
    expect(local.paths()).toEqual(['A.md'])
    expect(local.text('A.md')).toBe('mine')
  })
})

/** What `State.known` says of where files lie: no two entries ever at one path, or a run
 *  takes the one's file for the other's. */

import type { Known } from './model'

/** Files were renamed here: `moved` says where a path lies now. A name can only be free
 *  because its own file is gone: whatever was known there is deleted, not moved, which a
 *  path no file can have says to the next run. Whether anything changed. */
export function follow(known: Known[], moved: (at: string) => string): boolean {
  const came = known.filter((k) => moved(k.at) !== k.at)
  for (const k of came) k.at = moved(k.at)
  const taken = new Set(came.map((k) => k.at))
  for (const k of known) {
    if (came.includes(k)) continue
    while (taken.has(k.at)) k.at += '/'
    taken.add(k.at)
  }
  return came.length > 0
}

/** An earlier plugin might leave two entries at one path. Which of them the file is, nobody
 *  knows any more: both are forgotten, and the file and the pages meet anew by content. */
export function onePerPath(known: Known[]): Known[] {
  const count = new Map<string, number>()
  for (const { at } of known) count.set(at, (count.get(at) ?? 0) + 1)
  return known.filter((k) => count.get(k.at) === 1)
}

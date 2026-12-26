/** Names in a vault: which file systems take for one, what a conflict copy is called. */

import { isReserved, stemOf } from '../src/features/wiki/obsidian/stem'
import type { Kind } from './model'

export const kindOf = (path: string): Kind => (/[^/]\.md$/i.test(path) ? 'note' : 'file')

/** Two paths with one key are one file on some system. */
export const key = (path: string): string => path.normalize('NFC').toLowerCase()

export const depth = (path: string): number => path.split('/').length

export const folderOf = (path: string): string => path.slice(0, path.lastIndexOf('/') + 1)

function parts(path: string): [folder: string, stem: string, ending: string] {
  const folder = folderOf(path)
  const name = path.slice(folder.length)
  const dot = name.lastIndexOf('.')
  return dot > 0 ? [folder, name.slice(0, dot), name.slice(dot)] : [folder, name, '']
}

/** The path, or the first of `… 2`, `… 3` that nobody has. */
export function free(path: string, taken: (path: string) => boolean): string {
  const [folder, stem, ending] = parts(path)
  let found = path
  for (let n = 2; taken(found); n += 1) found = `${folder}${stem} ${n}${ending}`
  return found
}

/** Whether the path is `of` with a number, as `free` gives one. */
export function isNumbered(path: string, of: string): boolean {
  const [folder, stem, ending] = parts(of)
  const middle = path.slice(folder.length + stem.length, ending ? -ending.length : undefined)
  return / [2-9]\d*$| 1\d+$/.test(middle) && path === `${folder}${stem}${middle}${ending}`
}

/** A file's name without what Windows and Android refuse. */
function fittingName(name: string): string {
  if (!/[:*?"<>|]|[ .]$/.test(name) && !isReserved(name)) return name
  const clean = name.replace(/[:*?"<>|]+/g, ' ').replace(/^ +|[ .]+$/g, '')
  const fits = clean.replace(/ +(\.[^.]*)$/, '$1')
  if (isReserved(fits)) return fits.replace(/^[^.]+/, '$&_')
  return !fits || fits.startsWith('.') ? `_${fits}` : fits
}

/** Where the app has what is sent to it from here (`wiki/vault/names.py`): a note is named
 *  by its page's title, a file by a name every system can write. */
export function fitting(path: string): string {
  const names = path.split('/')
  if (kindOf(path) === 'file') return names.map(fittingName).join('/')
  return `${names.map((n, at) => stemOf(at < names.length - 1 ? n : n.slice(0, -'.md'.length))).join('/')}.md`
}

const COPY = / \((?:Konflikt|conflict) \d{4}-\d\d-\d\d \d{4}\)(?: \d+)?(?:\.[^./]+)?$/

/** A copy stays on this device: it is for its person to sort out. */
export const isConflictCopy = (path: string): boolean => COPY.test(path)

export function conflictCopy(path: string, now: Date, word: 'Konflikt' | 'conflict'): string {
  const [folder, stem, ending] = parts(path)
  const two = (n: number) => String(n).padStart(2, '0')
  const day = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`
  return `${folder}${stem} (${word} ${day} ${two(now.getHours())}${two(now.getMinutes())})${ending}`
}

/** Obsidian's own files and hidden ones never leave the device. */
export const isHidden = (path: string): boolean => path.split('/').some((p) => p.startsWith('.'))

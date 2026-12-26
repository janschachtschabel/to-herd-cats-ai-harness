// How the server names the file of a page (`backend/app/modules/wiki/vault/names.py`),
// for the page's links here and for the plugin (`frontend/obsidian`).

const FORBIDDEN = /[\p{Cc}\\/:*?"<>|#^[\]\s]+/gu
const RESERVED = /^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\.[^\n]*)?$/i
const MAX_BYTES = 200

const trimmed = (text: string) => text.replace(/^[ .]+|[ .]+$/g, '')

function cut(text: string, bytes: number): string {
  const raw = new TextEncoder().encode(text)
  if (raw.length <= bytes) return text
  let end = bytes
  while (end > 0 && (raw[end]! & 0xc0) === 0x80) end -= 1 // never within a character
  return new TextDecoder().decode(raw.subarray(0, end))
}

export const isReserved = (name: string): boolean => RESERVED.test(name)

/** The file name (without `.md`) of a page titled so. */
export function stemOf(title: string): string {
  const name = trimmed(title.normalize('NFC').replace(FORBIDDEN, ' '))
  const text = trimmed(cut(name, MAX_BYTES)) || 'Seite'
  return isReserved(text) ? `${text}_` : text
}

/** The name of the second, third … page a folder has of one name. */
export const numberedStem = (stem: string, count: number): string =>
  `${cut(stem, MAX_BYTES - ` ${count}`.length).replace(/[ .]+$/, '')} ${count}`

/** Connecting a space: what was typed is checked, the app names the space. */

import { normalizePath } from 'obsidian'
import type { Remote } from './model'
import type { Connection, Store } from './store'

export type Problem = 'badAddress' | 'badFolder' | 'folderTaken'

/** The app's origin (and path, if it lies below one); null for no web address. */
export function addressOf(typed: string): string | null {
  const text = typed.trim()
  try {
    const url = new URL(/^[a-z][a-z0-9+.-]*:\/\//i.test(text) ? text : `https://${text}`)
    if (!['https:', 'http:'].includes(url.protocol) || !url.hostname || url.username) return null
    return (url.origin + url.pathname).replace(/\/+$/, '')
  } catch {
    return null
  }
}

/** Signs in with the key and keeps the connection; an `ApiError` when the app refuses. */
export async function connect(
  store: Store,
  api: (address: string, key: string) => Remote,
  typed: { address: string; key: string; folder: string },
): Promise<Problem | { connection: Connection; canWrite: boolean }> {
  const address = addressOf(typed.address)
  if (!address) return 'badAddress'
  const key = typed.key.trim()
  const { space, can_write: canWrite } = await api(address, key).vault()
  const plain = space.name.replace(/[\\/:*?"<>|#^[\]]/g, ' ').replace(/^[. ]+|[. ]+$/g, '')
  const folder = normalizePath(typed.folder.trim() || plain || 'To Herd Cats')
  if (folder === '/' || folder.split('/').some((part) => part.startsWith('.'))) return 'badFolder'
  const nested = (a: string, b: string) => `${a}/`.startsWith(`${b}/`)
  const others = store.connections.filter((c) => c.space !== space.id)
  if (others.some((c) => nested(folder, c.folder) || nested(c.folder, folder))) return 'folderTaken'
  const connection = { space: space.id, name: space.name, address, key, folder }
  store.put(connection)
  return { connection, canWrite }
}

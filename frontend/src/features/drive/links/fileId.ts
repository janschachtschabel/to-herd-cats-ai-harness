const ID = /^[A-Za-z0-9_-]{1,128}$/

/** A Drive file's or folder's id from what a person pastes: the id itself or one of
 *  Google's addresses (`/file/d/<id>`, `/folders/<id>`, a Docs, Sheets or Slides
 *  `/d/<id>`, `?id=<id>`); null for anything else. The server checks the id's form
 *  again (`drive/ids.py`). */
export function fileIdOf(text: string): string | null {
  const value = text.trim()
  if (ID.test(value)) return value
  let url: URL
  try {
    url = new URL(value)
  } catch {
    return null
  }
  if (url.protocol !== 'https:' || !/(^|\.)google\.com$/.test(url.hostname)) return null
  const inPath = /\/(?:d|folders)\/([A-Za-z0-9_-]{1,128})(?:\/|$)/.exec(url.pathname)
  const found = inPath?.[1] ?? url.searchParams.get('id')
  return found && ID.test(found) ? found : null
}

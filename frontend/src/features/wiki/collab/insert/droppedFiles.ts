/** The files a paste or a drop is about. Copied text often brings a picture of itself
 *  along (Word, Excel), which is not what the person copied: where there is text, the
 *  editor pastes that; a picture copied in a browser comes with an `<img>` alone, a file
 *  copied in a file manager with its name. */
export function filesOf(data: DataTransfer | null): File[] {
  if (!data || data.files.length === 0) return []
  const html = data.getData('text/html')
  const said = html
    ? new DOMParser().parseFromString(html, 'text/html').body.textContent
    : data.getData('text/plain')
  const files = [...data.files]
  const names = new Set(files.map((file) => file.name))
  const lines = (said ?? '').split(/\r?\n|\r/).filter((line) => line.trim())
  return lines.every((line) => !html && names.has(line)) ? files : []
}

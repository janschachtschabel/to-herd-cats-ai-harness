/** The files a paste or a drop is about. Copied text often brings a picture of itself
 *  along (Word, Excel), which is not what the person copied: where there is text, the
 *  editor pastes that; a picture copied in a browser comes with an `<img>` alone. */
export function filesOf(data: DataTransfer | null): File[] {
  if (!data || data.files.length === 0) return []
  const html = data.getData('text/html')
  const said = html
    ? new DOMParser().parseFromString(html, 'text/html').body.textContent
    : data.getData('text/plain')
  return said?.trim() ? [] : [...data.files]
}

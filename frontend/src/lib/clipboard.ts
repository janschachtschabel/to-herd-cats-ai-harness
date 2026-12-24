/** Copies `text`; false when nothing was copied: a browser gives no clipboard to a page
 *  without https (but on localhost), and may refuse one it gives (audit 5, AU5-10). */
export async function copyText(text: string): Promise<boolean> {
  if (!navigator.clipboard) return false
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}

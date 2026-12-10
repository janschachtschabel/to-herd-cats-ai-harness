/** The types a file is taken over as a page from now (`drive/takeover.CONVERTERS`, plan
 *  M11 decision 10): Google Docs, Sheets and Slides, text, Markdown and HTML. PDF and
 *  Office files wait for M5's conversion; the server judges every take-over again (422
 *  `drive.conversion_unavailable`). */
export const CONVERTIBLE: ReadonlySet<string> = new Set([
  'application/vnd.google-apps.document',
  'application/vnd.google-apps.spreadsheet',
  'application/vnd.google-apps.presentation',
  'text/markdown',
  'text/x-markdown',
  'text/plain',
  'text/html',
])

export function convertible(mime: string): boolean {
  return CONVERTIBLE.has(mime)
}

/** What a version's summary says: free text, or the version a restore brought back. */
export type Summary = { text: string } | { restored: number }

const RESTORE = /^restore:(\d+)$/

/** The API writes `restore:<n>` for a restore and leaves its wording to the client. */
export function summaryOf(source: string, summary: string | null | undefined): Summary | null {
  if (!summary) return null
  const match = source === 'restore' ? RESTORE.exec(summary) : null
  return match ? { restored: Number(match[1]) } : { text: summary }
}

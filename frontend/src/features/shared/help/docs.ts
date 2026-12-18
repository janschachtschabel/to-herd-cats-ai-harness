/** Where the documents live (plan Schlusspaket Task 8): a fixed table, so a help link
 *  never carries a free address. The repository's main branch on GitHub. */
export const REPOSITORY = 'https://github.com/janschachtschabel/to-herd-cats-ai-harness'

export const DOCS = {
  konfiguration: 'docs/KONFIGURATION.md',
  sicherung: 'docs/SICHERUNG.md',
  ki: 'docs/KI.md',
  agenten: 'docs/AGENTEN.md',
  mcp: 'docs/MCP.md',
  kalender: 'docs/KALENDER.md',
  drive: 'docs/DRIVE.md',
  mail: 'docs/MAIL.md',
  anmeldung: 'docs/ANMELDUNG.md',
  hostinger: 'docs/HOSTINGER.md',
  benutzung: 'docs/BENUTZUNG.md',
} as const

export type DocName = keyof typeof DOCS

/** The address of `doc`, at `anchor` when given (a GitHub heading anchor). */
export function docUrl(doc: DocName, anchor?: string): string {
  const base = `${REPOSITORY}/blob/main/${DOCS[doc]}`
  return anchor ? `${base}#${encodeURIComponent(anchor)}` : base
}

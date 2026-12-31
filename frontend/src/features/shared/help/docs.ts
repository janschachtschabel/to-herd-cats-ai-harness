/** Where the documents live (plan Schlusspaket Task 8): a fixed table, so a help link
 *  never carries a free address. The repository's main branch on GitHub.
 *
 *  Every document exists in English, the main one, and in German (plan zweisprachige
 *  Doku, decision 6): a link leads to the reader's language. Anchors are keyed by a
 *  stable id and spelled per language, as GitHub derives them from each heading;
 *  `docs.test.ts` holds each to the headings of both files. */
export const REPOSITORY = 'https://github.com/janschachtschabel/to-herd-cats-ai-harness'

export type DocLanguage = 'en' | 'de'

interface Paths {
  en: string
  de: string
}

export const DOCS = {
  configuration: { en: 'docs/CONFIGURATION.md', de: 'docs/de/KONFIGURATION.md' },
  backup: { en: 'docs/BACKUP.md', de: 'docs/de/SICHERUNG.md' },
  ai: { en: 'docs/AI.md', de: 'docs/de/KI.md' },
  agents: { en: 'docs/AI-AGENTS.md', de: 'docs/de/AGENTEN.md' },
  chat: { en: 'docs/CHAT.md', de: 'docs/de/CHAT.md' },
  whiteboards: { en: 'docs/WHITEBOARDS.md', de: 'docs/de/WHITEBOARDS.md' },
  mcp: { en: 'docs/MCP.md', de: 'docs/de/MCP.md' },
  calendar: { en: 'docs/CALENDAR.md', de: 'docs/de/KALENDER.md' },
  drive: { en: 'docs/DRIVE.md', de: 'docs/de/DRIVE.md' },
  mail: { en: 'docs/MAIL.md', de: 'docs/de/MAIL.md' },
  wikiCare: { en: 'docs/WIKI-CARE.md', de: 'docs/de/WIKI-PFLEGE.md' },
  obsidian: { en: 'docs/OBSIDIAN.md', de: 'docs/de/OBSIDIAN.md' },
  signIn: { en: 'docs/SIGN-IN.md', de: 'docs/de/ANMELDUNG.md' },
  dockerServer: { en: 'docs/DOCKER-SERVER.md', de: 'docs/de/DOCKER-SERVER.md' },
  usage: { en: 'docs/USAGE.md', de: 'docs/de/BENUTZUNG.md' },
} as const satisfies Record<string, Paths>

export type DocName = keyof typeof DOCS

/** A heading the app links to: its document and its anchor in each language. */
interface Anchor {
  doc: DocName
  en: string
  de: string
}

export const ANCHORS = {
  passwordSignIn: {
    doc: 'signIn',
    en: 'signing-in-with-a-password',
    de: 'anmeldung-mit-passwort',
  },
  selfRegistration: {
    doc: 'signIn',
    en: 'self-registration-and-approval',
    de: 'selbstregistrierung-und-freigabe',
  },
  secondFactor: { doc: 'signIn', en: 'second-factor-totp', de: 'zweiter-faktor-totp' },
  backupAdministration: {
    doc: 'backup',
    en: 'in-the-administration',
    de: 'in-der-verwaltung',
  },
  backupDrive: {
    doc: 'backup',
    en: 'copies-in-google-drive',
    de: 'kopien-in-google-drive',
  },
  demoData: { doc: 'backup', en: 'demo-data', de: 'demo-daten' },
} as const satisfies Record<string, Anchor>

export type AnchorName = keyof typeof ANCHORS

/** The documents' language for an i18n language: German for `de…`, else English. */
export function docLanguage(language: string | undefined): DocLanguage {
  return language?.toLowerCase().startsWith('de') ? 'de' : 'en'
}

/** The address of `doc` in `language`, at `anchor` when given (it must belong to
 *  `doc`; a mismatch links the document's top). */
export function docUrl(doc: DocName, language: DocLanguage, anchor?: AnchorName): string {
  const base = `${REPOSITORY}/blob/main/${DOCS[doc][language]}`
  if (!anchor || ANCHORS[anchor].doc !== doc) return base
  return `${base}#${encodeURIComponent(ANCHORS[anchor][language])}`
}

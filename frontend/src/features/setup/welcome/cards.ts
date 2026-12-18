import { hasPermission } from '@/features/auth/queries'
import type { DocName } from '@/features/shared/help/docs'
import type { Me, Permission, Schemas } from '@/lib/api'

/** A step's state, read from what exists; nothing marks a step done by hand (plan
 *  Einrichtungsassistent, decision 12: no new backend state). */
export type CardState = 'open' | 'done' | 'unavailable'

export type CardName = 'people' | 'signIn' | 'secondFactor' | 'ai' | 'backup' | 'demo' | 'documents'

/** The page a card leads to; null where the card has none of its own. */
export type CardPage =
  '/admin/users' | '/admin/sign-in' | '/profile' | '/admin/ai' | '/admin/backup'

export interface Card {
  name: CardName
  state: CardState
  to: CardPage | null
  doc: DocName
  anchor?: string
}

/** What the page has read, each undefined until it has (an open step then). */
export interface WelcomeData {
  people?: number
  providers?: number
  totp?: Schemas['TotpStatusOut']
  connections?: number
  archives?: number
  /** null: the installation offers no demo data (404). */
  demo?: Schemas['DemoOut'] | null
}

interface Rule {
  name: CardName
  /** The right the card's page needs; none: everyone's. */
  needs?: Permission
  to: CardPage | null
  doc: DocName
  anchor?: string
  state: (data: WelcomeData) => CardState | null
}

const atLeast = (count: number | undefined, least: number): CardState =>
  count !== undefined && count >= least ? 'done' : 'open'

function demoState(demo: WelcomeData['demo']): CardState | null {
  if (demo === null) return null
  if (demo === undefined) return 'open'
  if (demo.load?.state === 'done' || demo.people.length > 0) return 'done'
  return !demo.fresh && !demo.backup_possible ? 'unavailable' : 'open'
}

const RULES: readonly Rule[] = [
  {
    name: 'people',
    needs: 'user.manage',
    to: '/admin/users',
    doc: 'anmeldung',
    anchor: 'anmeldung-mit-passwort',
    state: (data) => atLeast(data.people, 2),
  },
  {
    name: 'signIn',
    needs: 'user.manage',
    to: '/admin/sign-in',
    doc: 'anmeldung',
    anchor: 'selbstregistrierung-und-freigabe',
    state: (data) => atLeast(data.providers, 1),
  },
  {
    name: 'secondFactor',
    to: '/profile',
    doc: 'anmeldung',
    anchor: 'zweiter-faktor-totp',
    state: ({ totp }) => (totp?.enabled_at ? 'done' : totp?.unavailable ? 'unavailable' : 'open'),
  },
  {
    name: 'ai',
    needs: 'ai.manage',
    to: '/admin/ai',
    doc: 'ki',
    state: (data) => atLeast(data.connections, 1),
  },
  {
    name: 'backup',
    needs: 'backup.manage',
    to: '/admin/backup',
    doc: 'sicherung',
    anchor: 'in-der-verwaltung',
    state: (data) => atLeast(data.archives, 1),
  },
  {
    name: 'demo',
    needs: 'backup.manage',
    to: '/admin/backup',
    doc: 'sicherung',
    anchor: 'demo-daten',
    state: (data) => demoState(data.demo),
  },
  { name: 'documents', to: null, doc: 'benutzung', state: () => 'open' },
]

/** The cards `me` gets, in order, each with its state (pure). */
export function cardsFor(me: Me, data: WelcomeData): Card[] {
  const cards: Card[] = []
  for (const rule of RULES) {
    if (rule.needs && !hasPermission(me, rule.needs)) continue
    const state = rule.state(data)
    if (state === null) continue
    cards.push({ name: rule.name, state, to: rule.to, doc: rule.doc, anchor: rule.anchor })
  }
  return cards
}

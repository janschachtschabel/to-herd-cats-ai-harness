import type { Message } from '@/lib/api'
import type { Approval, Question } from './queries'

/** What a release card shows: waiting; approved and still to run, run, or not run
 *  because the object changed meanwhile (`stale`) or its step took too long and was
 *  undone (`failed`); rejected; expired. */
export type ApprovalView =
  'pending' | 'approved' | 'done' | 'stale' | 'failed' | 'rejected' | 'expired'

function expired(card: { state: string; expires_at: string }, now: number): boolean {
  return (
    card.state === 'expired' || (card.state === 'pending' && Date.parse(card.expires_at) <= now)
  )
}

/**
 * A release's state as the card shows it. After an approval the API's `outcome` tells
 * what became of the call: `stale` (the object changed since the person released it,
 * so nothing ran), `failed` (its step took too long and was undone) or `ran`. Without one yet it is "approved".
 */
export function approvalView(approval: Approval, now: number): ApprovalView {
  if (expired(approval, now)) return 'expired'
  if (approval.state === 'pending') return 'pending'
  if (approval.state === 'rejected') return 'rejected'
  if (approval.outcome === 'stale') return 'stale'
  if (approval.outcome === 'failed') return 'failed'
  return approval.outcome === 'ran' ? 'done' : 'approved'
}

/** Whether the person asked can still decide here (the server checks again). */
export function mayDecide(approval: Approval, meId: string | undefined, now: number): boolean {
  return approval.addressed_to === meId && approvalView(approval, now) === 'pending'
}

export type QuestionView = 'pending' | 'answered' | 'expired'

export function questionView(question: Question, now: number): QuestionView {
  if (expired(question, now)) return 'expired'
  return question.state === 'answered' ? 'answered' : 'pending'
}

/** What a call would change, for links: a page, a whiteboard and a ticket, from the call's
 *  arguments or else the server's summary (`tool: k=v, ...`); both are the person
 *  asked's alone, so anyone else gets none. */
export interface Subjects {
  pageId: string | null
  boardId: string | null
  ticketNumber: number | null
}

const UUID = /^[0-9a-fA-F-]{36}$/
const KEY = /^[A-Za-z]+-(\d{1,9})$/

type Named = Record<string, string>

function namedInArgs(args: Record<string, unknown>): Named {
  const named: Named = {}
  for (const [key, value] of Object.entries(args)) {
    if (typeof value === 'string') named[key] = value
  }
  return named
}

/** What the server's summary names (`tool: k=v, ...`). */
function namedInSummary(summary: string | null): Named {
  const named: Named = {}
  const list = (summary ?? '').split(': ').slice(1).join(': ')
  for (const part of list.split(', ')) {
    const at = part.indexOf('=')
    if (at > 0) named[part.slice(0, at)] = part.slice(at + 1)
  }
  return named
}

export function subjectsOf(approval: Pick<Approval, 'args' | 'summary'>): Subjects {
  const named = approval.args ? namedInArgs(approval.args) : namedInSummary(approval.summary)
  const id = (named: string | undefined) => (named && UUID.test(named) ? named : null)
  const key = named.key ? KEY.exec(named.key) : null
  return {
    pageId: id(named.page_id),
    boardId: id(named.board_id),
    ticketNumber: key ? Number(key[1]) : null,
  }
}

/** What a card says of a call in words. A space the call left out, the status, the time zone and whether an asked
 *  agent works on its own are the summary's: the server found them, where an argument may
 *  be an id or left out. */
export function wordsOf(approval: Pick<Approval, 'args' | 'summary'>): {
  title: string | null
  spaceId: string | null
  status: string | null
  zone: string | null
  onItsOwn: boolean
} {
  const found = namedInSummary(approval.summary)
  const args = approval.args ? namedInArgs(approval.args) : found
  const spaceId = args.space_id ?? found.space_id ?? null
  return {
    title: args.title?.trim() || null,
    spaceId: spaceId && UUID.test(spaceId) ? spaceId : null,
    status: found.status ?? null,
    zone: found.time_zone ?? null,
    onItsOwn: found.on_its_own === 'true',
  }
}

/** The arguments worth reading beside the diff (a page's full new text is the diff). */
export function shownArgs(approval: Approval): Record<string, unknown> | null {
  if (!approval.args) return null
  const { content_md: _content, ...rest } = approval.args
  return approval.diff_url ? rest : approval.args
}

/** An external tool's own name on a release card: the server names it in the summary
 *  ("<server> · <tool>"), for the person asked. Null for the catalog's tools, and for
 *  anyone else (the card's title then names the tool as the run does). */
export function externalToolOf(approval: Pick<Approval, 'external' | 'summary'>): string | null {
  if (!approval.external || approval.summary === null) return null
  const at = approval.summary.indexOf(' · ')
  return at >= 0 ? approval.summary.slice(at + 3) : approval.summary
}

/** Whether a message is shown as a run's card. */
export function isCard(message: Message): boolean {
  return (
    message.card !== null &&
    message.card !== undefined &&
    (message.card.type === 'approval' || message.card.type === 'question')
  )
}

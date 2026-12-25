import type { TFunction } from 'i18next'
import type { Conversation, Schemas } from '@/lib/api'

export type AgentStatus = Schemas['AgentStatus']
export const AGENT_STATUSES: readonly AgentStatus[] = ['draft', 'active', 'paused']

/** The system message an agent's run leaves when it stops without an answer. */
export const RUN_STOPPED = 'run.stopped'
/** The system message of a run that could not start or hand over (plan M6 task 8). */
export const RUN_REFUSED = 'run.refused'

/** Whether a system message is a run notice (shown as one, with its reason). */
export function isRunNotice(message: { kind: string; system?: { key: string } | null }): boolean {
  const key = message.system?.key
  return message.kind === 'system' && (key === RUN_STOPPED || key === RUN_REFUSED)
}

const STOP_REASONS = [
  'completed',
  'max_steps',
  'deadline',
  'no_progress',
  'rights_revoked',
  'policy_blocked',
  'provider_refused',
  'error',
  'cancelled',
  'waiting_timeout',
  'approval_expired',
  'budget',
] as const satisfies readonly Schemas['StopReason'][]

export type StopReason = Schemas['StopReason']
/** Every stop reason, for filters (the order of the run view's filter). */
export const STOP_REASONS_ALL: readonly StopReason[] = STOP_REASONS
// A stop reason the API gains fails the type check here until it is worded.
const EVERY_REASON: Exclude<StopReason, (typeof STOP_REASONS)[number]> extends never
  ? true
  : false = true
void EVERY_REASON

/** Whose daily budget stopped a run (the stop's `detail` for `budget`), in words. */
export function budgetScopeText(t: TFunction, detail: string | null): string | null {
  if (detail !== 'user' && detail !== 'agent' && detail !== 'organisation') return null
  return t(`agents.stop.budgetScope.${detail}`)
}

const FAULTS = [
  'unauthorized',
  'payment_required',
  'forbidden',
  'not_found',
  'rate_limited',
  'tools_refused',
  'effort_refused',
  'context_too_long',
  'request_refused',
  'provider_error',
  'redirect',
  'timeout',
  'unreachable',
  'blocked',
  'invalid_response',
  'secret_unavailable',
  'empty_answer',
  'bad_tool_calls',
] as const satisfies readonly Schemas['Fault'][]

type Fault = Schemas['Fault']
// A fault the API gains fails the type check here until it is worded.
const EVERY_FAULT: Exclude<Fault, (typeof FAULTS)[number]> extends never ? true : false = true
void EVERY_FAULT

/** What went wrong with a run's model call (the stop's `detail`), if it is known. */
export function faultOf(
  reason: string | null | undefined,
  detail: string | null | undefined,
): Fault | null {
  if (reason !== 'error' && reason !== 'provider_refused') return null
  return FAULTS.find((fault) => fault === detail) ?? null
}

// What an administrator can put right in the connection.
const IN_THE_CONNECTION: readonly Fault[] = [
  'unauthorized',
  'forbidden',
  'not_found',
  'tools_refused',
  'effort_refused',
  'request_refused',
  'redirect',
  'unreachable',
  'blocked',
  'invalid_response',
  'secret_unavailable',
]

/** Whether the AI connection's settings are where the fault can be put right. */
export function fixedInConnection(fault: Fault | null): boolean {
  return fault !== null && IN_THE_CONNECTION.includes(fault)
}

/** Why a run ended, in words: what went wrong with the model call where `detail` names
 *  it, else the reason (an unknown one gets a general sentence). */
export function stopText(
  t: TFunction,
  reason: string | null | undefined,
  detail?: string | null,
): string {
  const fault = faultOf(reason, detail)
  if (fault) return t(`agents.stop.because.${fault}`)
  const known = (STOP_REASONS as readonly string[]).includes(reason ?? '')
  return t(`agents.stop.${known ? (reason as string) : 'unknown'}`)
}

const NO_RUN_REASONS = [
  'ai.unavailable',
  'agent.draft',
  'agent.paused',
  'agent.responsible_inactive',
  'agent.connection_unavailable',
  'run.thread_reply',
  'run.waiting',
  'run.handover_limit',
  'agent.not_found',
  'agent.personal_disabled',
  'agent.external',
] as const

/** Why sending started no run (`agent_run.reason`), in words. */
export function noRunText(t: TFunction, reason: string): string {
  const known = (NO_RUN_REASONS as readonly string[]).includes(reason)
  return t(`agents.noRun.${known ? reason.replace('.', '_') : 'unknown'}`)
}

/** Whether a message is an agent's (an answer, a card): what carries the AI mark. */
export function byAgent(message: { kind: string; author?: { type: string } | null }): boolean {
  return (
    message.kind === 'agent' ||
    message.kind === 'approval' ||
    message.kind === 'question' ||
    message.author?.type === 'agent'
  )
}

/** The agent of a direct message with one, else null. */
export function agentOf(conversation: Conversation): { id: string; name: string } | null {
  if (conversation.kind !== 'dm') return null
  const agent = (conversation.participants ?? []).find((p) => p.type === 'agent')
  return agent ? { id: agent.id, name: agent.name } : null
}

/** Whether the conversation is the reader's DM alone with one agent: the only place
 *  "Neu beginnen" is offered (the server checks again). */
export function aloneWithAgent(conversation: Conversation, meId: string | undefined): boolean {
  if (conversation.kind !== 'dm' || !meId) return false
  const people = (conversation.participants ?? []).filter((p) => p.type !== 'agent')
  const agents = (conversation.participants ?? []).filter((p) => p.type === 'agent')
  return agents.length === 1 && people.length === 1 && people[0]!.id === meId
}

/** What a tool answers when it found nothing it may show (the backend's NOT_FOUND). */
const NOT_FOUND = 'Nothing found (or not readable).'

/** The sources an answer used: the pages and tickets its run read (found ones only),
 *  and how many results were redacted for the reader (spaces they may not read). */
export function sourcesOf(events: readonly Schemas['RunEventOut'][]): Sources {
  const seen = new Set<string>()
  const sources: Source[] = []
  let hidden = 0
  for (const event of events) {
    if (event.kind !== 'tool_call') continue
    const content = event.content as { source?: unknown; attrs?: Record<string, unknown> }
    if (event.redacted) {
      if (content.source === 'wiki' || content.source === 'ticket') hidden += 1
      continue
    }
    const text = (event.content as { text?: unknown }).text
    if (text === NOT_FOUND) continue
    const attrs = content.attrs ?? {}
    const source =
      content.source === 'wiki' && typeof attrs.id === 'string'
        ? ({ kind: 'page', id: attrs.id } as const)
        : content.source === 'ticket' && typeof attrs.key === 'string'
          ? ({ kind: 'ticket', key: attrs.key } as const)
          : null
    if (!source) continue
    const key = source.kind === 'page' ? `page:${source.id}` : `ticket:${source.key}`
    if (seen.has(key)) continue
    seen.add(key)
    sources.push(source)
  }
  return { sources, hidden }
}

export type Source = { kind: 'page'; id: string } | { kind: 'ticket'; key: string }
export type Sources = { sources: Source[]; hidden: number }

import type { TFunction } from 'i18next'
import { isoToZoned, knownZone, viewerZone } from '@/features/automations/zoned'
import { formatDateTime, formatDay } from '@/lib/format'
import type { Anchor } from '../recurrence/rrule'
import { ruleWords } from '../recurrence/words'
import type { EventProposal } from './queries'

/** When the proposed event takes place: its days when all-day (they float, the same
 *  in every zone), else its start and end in the viewer's zone. */
export function proposalWhen(proposal: EventProposal, locale: string, zone: string): string {
  if (proposal.all_day && proposal.first_day) {
    const first = formatDay(proposal.first_day, locale)
    const last = proposal.last_day ?? proposal.first_day
    return last === proposal.first_day ? first : `${first} – ${formatDay(last, locale)}`
  }
  const starts = formatDateTime(proposal.starts_at, locale, zone)
  return `${starts} – ${formatDateTime(proposal.ends_at, locale, zone)}`
}

/** Where the proposed rule starts: its first day (and time) in the event's own zone
 *  (the viewer's where this browser does not know it, as the event form reads it). */
function anchorOf(proposal: EventProposal): Anchor {
  if (proposal.all_day)
    return { day: proposal.first_day ?? proposal.starts_at.slice(0, 10), allDay: true, zone: 'UTC' }
  const zone = proposal.time_zone ? knownZone(proposal.time_zone, viewerZone()) : 'UTC'
  const wall = isoToZoned(proposal.starts_at, zone)
  return { day: wall.date, allDay: false, zone, time: wall.time }
}

/** How the proposed event repeats, in words (null: it does not). */
export function proposalRule(proposal: EventProposal, locale: string, t: TFunction): string | null {
  const words = ruleWords(proposal.rrule, [], anchorOf(proposal), locale, t)
  if (!words) return null
  return words.custom ? `${words.text}: ${words.custom}` : words.text
}

/** A text runs past the card's few lines and so folds. */
export function isLong(text: string): boolean {
  return text.length > 160 || text.split('\n').length > 3
}

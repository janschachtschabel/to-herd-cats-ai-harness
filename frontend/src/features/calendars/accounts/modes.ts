import type { TFunction } from 'i18next'
import type { Schemas } from '@/lib/api'

type LinkMode = Schemas['LinkMode']
type Link = Pick<Schemas['LinkOut'], 'state' | 'held_back'>

const ALL: readonly LinkMode[] = ['two_way', 'read_only', 'busy_only']

/** The modes a remote calendar may be linked in: `two_way` only where its provider
 *  lets it be written (else 409 `calendar_sync.remote_read_only`). */
export function modeChoices(writable: boolean): readonly LinkMode[] {
  return writable ? ALL : ALL.filter((mode) => mode !== 'two_way')
}

/** Every mode a stored link may change to; the provider judges `two_way` again. */
export const LINK_MODES = ALL

/** A change to or from `busy_only`, and any change away from `two_way` (M10b-A-2),
 *  empties the calendar and reads it anew (changes from here not sent yet are lost,
 *  people invited here lose its events): asked first (RC-M10b-3). */
export function emptiesOnChange(from: LinkMode, to: LinkMode): boolean {
  return from !== to && (from === 'busy_only' || to === 'busy_only' || from === 'two_way')
}

/** The question before a change `emptiesOnChange` holds, worded for its case. */
export function changeQuestion(
  t: TFunction,
  from: LinkMode,
  to: LinkMode,
): { title: string; text: string } {
  if (to === 'busy_only')
    return { title: t('calendar.accounts.busyOnlyTitle'), text: t('calendar.accounts.emptiesText') }
  if (from === 'busy_only')
    return {
      title: t('calendar.accounts.contentAgainTitle'),
      text: t('calendar.accounts.emptiesText'),
    }
  return { title: t('calendar.accounts.readOnlyTitle'), text: t('calendar.accounts.readOnlyText') }
}

/** What a link's state says beyond „fine“: too large, gone at its provider, changes
 *  held back. */
export function linkNotes(t: TFunction, link: Link): string[] {
  const notes: string[] = []
  if (link.state === 'too_large') notes.push(t('calendar.accounts.link.tooLarge'))
  if (link.state === 'gone') notes.push(t('calendar.accounts.link.gone'))
  if (link.held_back > 0)
    notes.push(t('calendar.accounts.link.heldBack', { count: link.held_back }))
  return notes
}

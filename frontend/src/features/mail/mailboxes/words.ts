import type { TFunction } from 'i18next'
import { codeText } from '@/lib/errors'
import type { Mailbox } from '../queries'

/** A mailbox's name: its label, else its address (a Gmail mailbox has none until the
 *  first consent came back). */
export function mailboxName(t: TFunction, mailbox: Pick<Mailbox, 'label' | 'address'>): string {
  return mailbox.label || mailbox.address || t('mail.mailboxes.unnamed')
}

/** A mailbox's state in words; a pause names what paused it. */
export function stateText(t: TFunction, mailbox: Pick<Mailbox, 'state' | 'pause_code'>): string {
  if (mailbox.state === 'paused' && mailbox.pause_code) {
    return t(`mail.mailboxes.state.paused_${mailbox.pause_code}`)
  }
  return t(`mail.mailboxes.state.${mailbox.state}`)
}

/** Why it is as it is: its last code in words, when it has one with a text. */
export function whyText(t: TFunction, mailbox: Pick<Mailbox, 'last_code'>): string {
  return mailbox.last_code ? codeText(t, mailbox.last_code) : ''
}

/** Reading and sending work while the mailbox is usable (`active`, or `failing`: its
 *  server answered badly of late but is still asked). */
export function usable(mailbox: Pick<Mailbox, 'state'>): boolean {
  return mailbox.state === 'active' || mailbox.state === 'failing'
}

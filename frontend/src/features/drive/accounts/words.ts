import type { TFunction } from 'i18next'
import { codeText } from '@/lib/errors'
import type { DriveAccount } from '../queries'

/** A connection's state in words (`active`, `needs_reconnect`, `paused` by the switch
 *  or because its person was deactivated). */
export function stateText(t: TFunction, account: DriveAccount): string {
  if (account.state === 'paused') {
    return account.pause_code === 'switch_off'
      ? t('drive.accounts.state.paused_switch')
      : t('drive.accounts.state.paused')
  }
  if (account.state === 'needs_reconnect') return t('drive.accounts.state.needs_reconnect')
  return t('drive.accounts.state.active')
}

/** Why it is as it is: its last code in words, when it has one with a text. */
export function whyText(t: TFunction, account: DriveAccount): string {
  return account.last_code ? codeText(t, account.last_code) : ''
}

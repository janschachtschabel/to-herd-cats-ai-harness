import type { TFunction } from 'i18next'
import type { SystemEntry } from '@/lib/api'

/** Who made a timeline entry, in words: the installation itself (`type` `system`, a
 *  ticket the mail intake reported, M11 task 15a) is worded, never its stored name. */
export function actorName(t: TFunction, actor: SystemEntry['actor']): string {
  if (actor?.type === 'system') return t('messaging.mail.intake')
  return actor?.name ?? t('messaging.system.someone')
}

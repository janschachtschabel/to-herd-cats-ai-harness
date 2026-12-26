import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { SwitchedOff } from '@/features/shared/help/SwitchedOff'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { mailAbilities, mailboxAbilities } from '../abilities'
import { useMailboxes, type Mailbox } from '../queries'
import { ConnectChoices } from './ConnectChoices'
import { MailboxRow } from './MailboxRow'

/** At most three mailboxes a person, and three a space (the server counts again). */
export const MAX_MAILBOXES = 3

function restsBySwitch(mine: readonly Mailbox[]): boolean {
  return mine.some((box) => box.state === 'paused' && box.pause_code === 'switch_off')
}

/** „E-Mail“ in the profile: her own mailboxes. Without `mail.connect` (a guest, or mail
 *  switched off) nothing is offered but letting go of what she has; with none and no
 *  right, only who manages mail is told it is off. */
export function Mailboxes() {
  const { t } = useTranslation()
  const id = useId()
  const me = useMe()
  const abilities = mailAbilities(me, null)
  const mailboxes = useMailboxes()
  const mine = (mailboxes.data ?? []).filter((box) => box.ownership === 'person')
  if (!abilities.connect && mine.length === 0) {
    // Only who can switch it on is told that it is off (review row P4, B13).
    if (!abilities.manage) return null
    return (
      <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-3 border-t pt-6">
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('mail.mailboxes.title')}
        </h2>
        <SwitchedOff area="mail" />
      </section>
    )
  }
  return (
    <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-3 border-t pt-6">
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('mail.mailboxes.title')}
        </h2>
        <p className="text-sm text-muted-foreground">
          {abilities.connect
            ? t('mail.mailboxes.hint')
            : restsBySwitch(mine)
              ? t('mail.mailboxes.off')
              : t('mail.mailboxes.noConnect')}
        </p>
      </div>
      {mailboxes.isPending ? (
        <LoadingState rows={1} />
      ) : mailboxes.isError ? (
        <ErrorState error={mailboxes.error} onRetry={() => void mailboxes.refetch()} />
      ) : mine.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('mail.mailboxes.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {mine.map((box) => (
            <MailboxRow key={box.id} mailbox={box} abilities={mailboxAbilities(me, box, null)} />
          ))}
        </ul>
      )}
      {abilities.connect &&
        !mailboxes.isPending &&
        (mine.length < MAX_MAILBOXES ? (
          <ConnectChoices />
        ) : (
          <p className="text-sm text-muted-foreground">{t('mail.mailboxes.limit')}</p>
        ))}
    </section>
  )
}

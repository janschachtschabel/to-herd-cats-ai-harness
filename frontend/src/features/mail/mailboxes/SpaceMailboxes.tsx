import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { SwitchedOff } from '@/features/shared/help/SwitchedOff'
import { ErrorState, LoadingState } from '@/features/shared/states'
import type { Space } from '@/lib/api'
import { mailAbilities, mailboxAbilities } from '../abilities'
import { useMailboxes } from '../queries'
import { ConnectChoices } from './ConnectChoices'
import { MAX_MAILBOXES } from './Mailboxes'
import { MailboxRow } from './MailboxRow'

/** „Team-Postfächer“ on a team or open space's page (never a personal space): its
 *  mailboxes, for everyone who reads mail there; the moderation connects (also with
 *  `mail.connect`), changes, lets go and switches the intake. */
export function SpaceMailboxes({ space }: { space: Space }) {
  const { t } = useTranslation()
  const id = useId()
  const me = useMe()
  const abilities = mailAbilities(me, space.my_role)
  const shown = space.kind !== 'personal' && abilities.read
  const mailboxes = useMailboxes({ enabled: shown })
  if (!shown) return null
  const ours = (mailboxes.data ?? []).filter((box) => box.space_id === space.id)
  return (
    <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-3">
      <div>
        <h3 id={`${id}-title`} className="text-base font-semibold">
          {t('mail.mailboxes.space.title')}
        </h3>
        <p className="text-sm text-muted-foreground">{t('mail.mailboxes.space.who')}</p>
      </div>
      {mailboxes.isPending ? (
        <LoadingState rows={1} />
      ) : mailboxes.isError ? (
        <ErrorState error={mailboxes.error} onRetry={() => void mailboxes.refetch()} />
      ) : ours.length === 0 ? (
        <>
          <p className="text-sm text-muted-foreground">{t('mail.mailboxes.space.none')}</p>
          {!abilities.connect && <SwitchedOff area="mail" />}
        </>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {ours.map((box) => (
            <MailboxRow
              key={box.id}
              mailbox={box}
              abilities={mailboxAbilities(me, box, space.my_role)}
            />
          ))}
        </ul>
      )}
      {abilities.moderate &&
        abilities.connect &&
        !mailboxes.isPending &&
        ours.length < MAX_MAILBOXES && <ConnectChoices spaceId={space.id} />}
    </section>
  )
}

import { Link } from '@tanstack/react-router'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { NativeSelect } from '@/components/ui/native-select'
import { useChannels } from '@/features/messaging/queries'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { LoadingState } from '@/features/shared/states'
import { useSpaces } from '@/features/spaces/queries'
import { ticketAbilities } from '@/features/tickets/abilities'
import { ApiError } from '@/lib/api'
import { useTakeOver } from '../mutations'

export type TakeOverKind = 'ticket' | 'thread'

/** Taking a mail over: into a new ticket of a space where she creates tickets, or as
 *  her message into a channel she writes in. The server reads the mail again for it and
 *  judges every right again; a mail made into a ticket before names that ticket (only
 *  to who may read it). */
export function TakeOverDialog({
  kind,
  mailboxId,
  remoteId,
  onClose,
}: {
  kind: TakeOverKind
  mailboxId: string
  remoteId: string
  onClose: () => void
}) {
  const { t } = useTranslation()
  const take = useTakeOver(mailboxId)
  const spaces = useSpaces()
  const channels = useChannels()
  const [chosen, setChosen] = useState<string | null>(null)
  const options =
    kind === 'ticket'
      ? spaces.items
          .filter((space) => ticketAbilities(space.my_role).create)
          .map((space) => ({ id: space.id, name: space.name }))
      : channels.items
          .filter((channel) => channel.can_post && !channel.archived_at)
          .map((channel) => ({ id: channel.id, name: channel.name ?? '' }))
  const list = kind === 'ticket' ? spaces : channels
  const loading = list.isPending
  // Both lists come in pages: the rest is one press away (review M11 R16-6).
  const more = list.hasMore ? (
    <Button
      type="button"
      variant="outline"
      size="sm"
      className="self-start"
      onClick={list.loadMore}
      disabled={list.loadingMore}
    >
      {list.loadingMore ? t('states.loadingMore') : t('actions.loadMore')}
    </Button>
  ) : null
  const target = chosen ?? options[0]?.id ?? null
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!target) return
    take.mutate({
      remoteId,
      target:
        kind === 'ticket'
          ? { kind: 'ticket', spaceId: target }
          : { kind: 'thread', conversationId: target, threadRootId: null },
    })
  }
  const taken = takenBefore(take.error)
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            {kind === 'ticket' ? t('mail.takeOver.ticketTitle') : t('mail.takeOver.threadTitle')}
          </DialogTitle>
          <DialogDescription>
            {kind === 'ticket' ? t('mail.takeOver.ticketText') : t('mail.takeOver.threadText')}
          </DialogDescription>
        </DialogHeader>
        {take.isSuccess ? (
          <div role="status" className="flex flex-col gap-2 text-sm">
            {take.data.ticket_number != null ? (
              <>
                <p>{t('mail.takeOver.ticketDone', { key: take.data.ticket_key })}</p>
                <TicketLink number={take.data.ticket_number} />
              </>
            ) : (
              <>
                <p>{t('mail.takeOver.threadDone')}</p>
                {take.data.conversation_id && (
                  <Link
                    to="/c/$conversationId"
                    params={{ conversationId: take.data.conversation_id }}
                    className="underline underline-offset-2"
                  >
                    {t('mail.takeOver.open')}
                  </Link>
                )}
              </>
            )}
          </div>
        ) : loading ? (
          <LoadingState rows={1} />
        ) : !target ? (
          (more ?? (
            <p className="text-sm text-muted-foreground">
              {kind === 'ticket' ? t('mail.takeOver.noSpace') : t('mail.takeOver.noConversation')}
            </p>
          ))
        ) : (
          <form className="flex flex-col gap-3" onSubmit={submit}>
            <Field
              label={kind === 'ticket' ? t('mail.takeOver.space') : t('mail.takeOver.conversation')}
            >
              {(props) => (
                <NativeSelect {...props} value={target} onChange={(e) => setChosen(e.target.value)}>
                  {options.map((option) => (
                    <option key={option.id} value={option.id}>
                      {option.name}
                    </option>
                  ))}
                </NativeSelect>
              )}
            </Field>
            {more}
            {taken ? (
              <div role="status" className="flex flex-col gap-1 text-sm">
                <p>{t('mail.takeOver.taken', { key: taken.key })}</p>
                <TicketLink number={taken.number} />
              </div>
            ) : (
              <SaveError error={take.error} />
            )}
            <FormActions>
              <Button type="button" variant="outline" onClick={onClose}>
                {t('actions.cancel')}
              </Button>
              <Button type="submit" disabled={take.isPending}>
                {t('mail.takeOver.submit')}
              </Button>
            </FormActions>
          </form>
        )}
      </DialogContent>
    </Dialog>
  )
}

function TicketLink({ number }: { number: number }) {
  const { t } = useTranslation()
  return (
    <Link
      to="/tickets/$number"
      params={{ number: String(number) }}
      className="underline underline-offset-2"
    >
      {t('mail.takeOver.open')}
    </Link>
  )
}

/** A 409 `mail.already_taken` that names the ticket (only to who reads it). */
function takenBefore(error: unknown): { key: string; number: number } | null {
  if (!(error instanceof ApiError) || error.code !== 'mail.already_taken') return null
  const { key, number } = error.details ?? {}
  return typeof key === 'string' && typeof number === 'number' ? { key, number } : null
}

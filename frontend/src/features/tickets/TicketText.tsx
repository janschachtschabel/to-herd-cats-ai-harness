import { Link2, Pencil } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { MessageMarkdown } from '@/features/messaging/MessageMarkdown'
import { FavoriteButton } from '@/features/quick/FavoriteButton'
import { copyLink } from '@/features/shared/copyLink'
import { FormActions, SaveError } from '@/features/shared/forms'
import type { Ticket } from '@/lib/api'
import { useDraftGuard } from './useDraftGuard'
import { useTicketSave } from './useTicketSave'

const MAX_TITLE = 200
const MAX_DESCRIPTION = 100_000

/** The title, and with `ticket.edit` a field to change it. */
export function TicketTitle({
  ticket,
  editable,
  heading: Heading = 'h1',
}: {
  ticket: Ticket
  editable: boolean
  heading?: 'h1' | 'h2'
}) {
  const { t } = useTranslation()
  const [draft, setDraft] = useState<string | null>(null)
  // The version the draft is based on: a live change meanwhile is a conflict, not lost.
  const [base, setBase] = useState(ticket.version)
  const save = useTicketSave(ticket)
  useDraftGuard(draft !== null && draft !== ticket.title)
  const reload = () => void save.reload().then((fresh) => setBase(fresh.version))
  if (draft === null) {
    return (
      <div className="flex items-start gap-2">
        <Heading
          id="ticket-title"
          className="min-w-0 flex-1 text-2xl font-semibold tracking-tight break-words"
        >
          {ticket.title}
        </Heading>
        <FavoriteButton kind="ticket" id={ticket.id} size="icon-sm" />
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label={t('copyLink.action')}
          onClick={() => void copyLink(t, `/tickets/${ticket.number}`)}
        >
          <Link2 aria-hidden />
        </Button>
        {editable && (
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={t('tickets.view.editTitle')}
            onClick={() => {
              setBase(ticket.version)
              setDraft(ticket.title)
            }}
          >
            <Pencil aria-hidden />
          </Button>
        )}
      </div>
    )
  }
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const title = draft.trim()
    if (!title || title.length > MAX_TITLE) return
    if (title === ticket.title) return setDraft(null)
    save.mutate({ title, base }, { onSuccess: () => setDraft(null) })
  }
  return (
    <form
      onSubmit={submit}
      className="flex flex-col gap-2"
      aria-label={t('tickets.view.editTitle')}
    >
      <Heading id="ticket-title" className="sr-only">
        {ticket.title}
      </Heading>
      <Input
        aria-label={t('tickets.fields.title')}
        value={draft}
        maxLength={MAX_TITLE}
        autoFocus
        onChange={(event) => setDraft(event.target.value)}
      />
      <SaveError error={save.error} onReload={reload} />
      <FormActions>
        <Button type="button" variant="outline" onClick={() => setDraft(null)}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={save.isPending || !draft.trim()}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

/** The description in Markdown (the messages' safe renderer), and with `ticket.edit`
 *  a field to change it. */
export function TicketDescription({ ticket, editable }: { ticket: Ticket; editable: boolean }) {
  const { t } = useTranslation()
  const [draft, setDraft] = useState<string | null>(null)
  const [base, setBase] = useState(ticket.version)
  const save = useTicketSave(ticket)
  useDraftGuard(draft !== null && draft !== ticket.description_md)
  const reload = () => void save.reload().then((fresh) => setBase(fresh.version))
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (draft === null || draft.length > MAX_DESCRIPTION) return
    if (draft === ticket.description_md) return setDraft(null)
    save.mutate({ description_md: draft, base }, { onSuccess: () => setDraft(null) })
  }
  return (
    <section aria-labelledby="ticket-description" className="flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <h2 id="ticket-description" className="text-sm font-semibold">
          {t('tickets.fields.description')}
        </h2>
        {editable && draft === null && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setBase(ticket.version)
              setDraft(ticket.description_md)
            }}
          >
            <Pencil aria-hidden />
            {t('tickets.view.editDescription')}
          </Button>
        )}
      </div>
      {draft === null ? (
        ticket.description_md.trim() === '' ? (
          <p className="text-sm text-muted-foreground">{t('tickets.view.noDescription')}</p>
        ) : (
          <MessageMarkdown markdown={ticket.description_md} />
        )
      ) : (
        <form onSubmit={submit} className="flex flex-col gap-2">
          <Textarea
            aria-label={t('tickets.fields.description')}
            aria-describedby="ticket-description-hint"
            rows={10}
            autoFocus
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
          />
          <p id="ticket-description-hint" className="text-xs text-muted-foreground">
            {draft.length > MAX_DESCRIPTION
              ? t('validation.tooLong', { count: MAX_DESCRIPTION })
              : t('tickets.fields.markdownHint')}
          </p>
          <SaveError error={save.error} onReload={reload} />
          <FormActions>
            <Button type="button" variant="outline" onClick={() => setDraft(null)}>
              {t('actions.cancel')}
            </Button>
            <Button type="submit" disabled={save.isPending || draft.length > MAX_DESCRIPTION}>
              {t('actions.save')}
            </Button>
          </FormActions>
        </form>
      )}
    </section>
  )
}

import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { Field, FormActions, isConflict, SaveError } from '@/features/shared/forms'
import { useTypedVersion } from '@/features/shared/opened'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { addressList, parseAddresses } from '../format'
import { useDraftMutations, useSendDraft, type DraftFields } from '../mutations'
import { useDraft, type Draft, type Mailbox } from '../queries'
import { SendDialog } from './SendDialog'
import { SendState } from './SendState'

/** One draft: changed and saved at its version, sent after she confirmed exactly the
 *  recipients it holds. A failed one names why and stays changeable; one whose outcome
 *  is unknown offers only sending again, with a warning; one sending or sent is read
 *  only. `onGone`: it was discarded. */
export function DraftEditor({
  draftId,
  mailbox,
  onGone,
}: {
  draftId: string
  mailbox: Mailbox
  onGone: () => void
}) {
  const draft = useDraft(draftId)
  if (draft.isPending) return <LoadingState rows={4} />
  if (draft.isError) return <ErrorState error={draft.error} onRetry={() => void draft.refetch()} />
  return <DraftForm key={draftId} draft={draft.data} mailbox={mailbox} onGone={onGone} />
}

interface Values {
  to: string
  cc: string
  subject: string
  text: string
}

const valuesOf = (draft: Draft): Values => ({
  to: addressList(draft.to),
  cc: addressList(draft.cc),
  subject: draft.subject,
  text: draft.text,
})

type Opened = { value: Values; version: number }
const openedOf = (draft: Draft): Opened => ({ value: valuesOf(draft), version: draft.version })

const EDITABLE = new Set(['draft', 'failed'])

function DraftForm({
  draft,
  mailbox,
  onGone,
}: {
  draft: Draft
  mailbox: Mailbox
  onGone: () => void
}) {
  const { t } = useTranslation()
  const { save, discard } = useDraftMutations(mailbox.id)
  const send = useSendDraft()
  // What she typed, with the draft it was typed over: untouched, the fields follow the
  // draft; typed over, a colleague's change meanwhile is a conflict (AU5-5).
  const [typed, setTyped] = useState<{ values: Values; opened: Opened } | null>(null)
  const live = openedOf(draft)
  const version = useTypedVersion(typed?.opened ?? live, live, save.error)
  const values = typed?.values ?? live.value
  const [confirming, setConfirming] = useState<Draft | null>(null)
  const [discarding, setDiscarding] = useState(false)
  const editable = EDITABLE.has(draft.state)
  const unknown = draft.state === 'unknown'
  const to = parseAddresses(values.to)
  const cc = parseAddresses(values.cc)
  const invalid = [...to.invalid, ...cc.invalid]
  const dirty = JSON.stringify(values) !== JSON.stringify(live.value)
  const conflict = isConflict(save.error)

  const set = (key: keyof Values, value: string) =>
    setTyped({
      values: { ...values, [key]: value },
      opened: typed && dirty ? typed.opened : live,
    })
  const fields = (): DraftFields => ({
    to: to.people,
    cc: cc.people,
    subject: values.subject,
    text: values.text,
  })
  /** Saves what stands in the fields at the version it was typed over, or, once she was
   *  told of a conflict, at the one that conflict was about. What she types meanwhile stays. */
  const store = async () => {
    const saved = await save
      .mutateAsync({ draft: { ...draft, version }, body: fields() })
      .catch(() => null)
    if (saved)
      setTyped((now) => (now === typed ? null : now && { ...now, opened: openedOf(saved) }))
    return saved
  }
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (invalid.length === 0) void store()
  }
  const toSend = async () => {
    if (invalid.length > 0) return
    // What goes out is what is saved: save first, then ask with the saved recipients.
    const saved = dirty ? await store() : draft
    if (saved) setConfirming(saved)
  }

  return (
    <section className="flex flex-col gap-3" aria-labelledby="draft-title">
      <h2 id="draft-title" className="text-lg font-semibold">
        {draft.reply ? t('mail.draft.reply') : t('mail.draft.title')}
      </h2>
      <SendState draft={draft} />
      <form className="flex flex-col gap-3" onSubmit={submit}>
        <fieldset disabled={!editable} className="flex flex-col gap-3">
          <Field
            label={t('mail.draft.to')}
            hint={t('mail.draft.recipientsHint')}
            error={to.invalid[0] && t('mail.draft.invalidAddress', { value: to.invalid[0] })}
          >
            {(props) => (
              <Input {...props} value={values.to} onChange={(e) => set('to', e.target.value)} />
            )}
          </Field>
          <Field
            label={t('mail.draft.cc')}
            error={cc.invalid[0] && t('mail.draft.invalidAddress', { value: cc.invalid[0] })}
          >
            {(props) => (
              <Input {...props} value={values.cc} onChange={(e) => set('cc', e.target.value)} />
            )}
          </Field>
          <Field label={t('mail.draft.subject')}>
            {(props) => (
              <Input
                {...props}
                maxLength={500}
                value={values.subject}
                onChange={(e) => set('subject', e.target.value)}
              />
            )}
          </Field>
          <Field label={t('mail.draft.text')}>
            {(props) => (
              <Textarea
                {...props}
                rows={12}
                maxLength={100_000}
                value={values.text}
                onChange={(e) => set('text', e.target.value)}
              />
            )}
          </Field>
        </fieldset>
        {conflict ? (
          <p role="status" className="text-sm">
            {t('mail.draft.conflictKept')}
          </p>
        ) : (
          <SaveError error={save.error} />
        )}
        {save.isSuccess && !dirty && (
          <p role="status" className="text-sm text-muted-foreground">
            {t('mail.draft.saved')}
          </p>
        )}
        {!editable && !unknown && (
          <p className="text-sm text-muted-foreground">{t('mail.draft.readOnly')}</p>
        )}
        <FormActions>
          {(editable || unknown) && (
            <Button type="button" variant="ghost" onClick={() => setDiscarding(true)}>
              {t('mail.draft.discard')}
            </Button>
          )}
          {editable && (
            <>
              <Button type="submit" variant="outline" disabled={save.isPending || !dirty}>
                {t('mail.draft.save')}
              </Button>
              <Button type="button" disabled={save.isPending} onClick={() => void toSend()}>
                {t('mail.draft.send')}
              </Button>
            </>
          )}
          {unknown && (
            <Button type="button" variant="destructive" onClick={() => setConfirming(draft)}>
              {t('mail.draft.resend')}
            </Button>
          )}
        </FormActions>
      </form>
      {confirming && (
        <SendDialog
          draft={confirming}
          from={mailbox.address ?? ''}
          again={unknown}
          pending={send.isPending}
          error={send.error}
          onClose={() => {
            setConfirming(null)
            send.reset()
          }}
          onSend={() =>
            send.mutate(
              { draft: confirming, again: unknown },
              { onSuccess: () => setConfirming(null) },
            )
          }
        />
      )}
      <ConfirmDialog
        open={discarding}
        onOpenChange={(open) => {
          setDiscarding(open)
          if (!open) discard.reset()
        }}
        title={t('mail.draft.discardTitle')}
        text={unknown ? t('mail.draft.discardUnknownText') : t('mail.draft.discardText')}
        confirmLabel={t('mail.draft.discard')}
        destructive
        pending={discard.isPending}
        error={discard.error}
        onConfirm={() => discard.mutate(draft, { onSuccess: onGone })}
      />
    </section>
  )
}

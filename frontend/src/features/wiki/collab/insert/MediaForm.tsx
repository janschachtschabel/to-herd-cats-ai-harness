import type { Editor } from '@tiptap/react'
import { Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions } from '@/features/shared/forms'
import { LoadMore } from '@/features/shared/states'
import type { Attachment } from '@/lib/api'
import { isImage } from '../../attachments/markdown'
import { useAttachments, type useUploadAttachment } from '../../attachments/queries'
import { WikiError } from '../../WikiError'
import { insertAttachment, nameWithoutEnding } from './media'

export type MediaKind = 'image' | 'file'

/** A file from the computer (uploaded on submit) or one the page has already; an image
 *  with the description people read who do not see it. */
export function MediaForm({
  kind,
  editor,
  readOnly,
  pageId,
  upload,
  onDone,
  onCancel,
}: {
  kind: MediaKind
  editor: Editor
  readOnly: boolean
  pageId: string
  upload: ReturnType<typeof useUploadAttachment>
  onDone: () => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const input = useRef<HTMLInputElement>(null)
  const list = useAttachments(pageId)
  const existing = list.items.filter((item) => isImage(item) === (kind === 'image'))
  const [chosen, setChosen] = useState<File | Attachment | null>(null)
  const [uploaded, setUploaded] = useState<Attachment | null>(null)
  const [alt, setAlt] = useState<string | null>(null)
  const [tried, setTried] = useState(false)
  const existingOne = chosen && 'filename' in chosen ? chosen : null
  const fromComputer = chosen && !('filename' in chosen) ? chosen : null
  const name = existingOne?.filename ?? fromComputer?.name ?? ''
  const choose = (next: File | Attachment | null) => {
    upload.reset()
    setUploaded(null)
    setChosen(next)
  }

  async function submit() {
    setTried(true)
    if (!existingOne && !fromComputer) return
    // A file once uploaded is not uploaded again when only inserting it failed.
    let attachment = existingOne ?? uploaded
    if (!attachment && fromComputer) {
      attachment = await upload.mutateAsync(fromComputer).catch(() => null)
      if (!attachment) return // `upload.error` says why
      setUploaded(attachment)
    }
    if (attachment && insertAttachment(editor, attachment, { alt: alt ?? undefined }) !== null)
      onDone()
  }

  return (
    <form
      noValidate
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        void submit()
      }}
    >
      <div className="flex flex-col items-start gap-1.5">
        <input
          ref={input}
          type="file"
          className="sr-only"
          tabIndex={-1}
          accept={
            kind === 'image' ? 'image/png,image/jpeg,image/gif,image/webp,image/svg+xml' : undefined
          }
          aria-label={t(`wiki.live.insert.${kind}.choose`)}
          onChange={(event) => {
            const file = event.target.files?.[0]
            if (file) choose(file)
            event.target.value = ''
          }}
        />
        <Button
          type="button"
          variant="outline"
          disabled={upload.isPending}
          onClick={() => input.current?.click()}
        >
          <Upload aria-hidden />
          {t(`wiki.live.insert.${kind}.choose`)}
        </Button>
        {fromComputer && (
          <p role="status" className="text-sm break-all">
            {t('wiki.live.insert.chosen', { name })}
          </p>
        )}
      </div>
      {existing.length > 0 && (
        <Field label={t(`wiki.live.insert.${kind}.existing`)}>
          {(props) => (
            <NativeSelect
              {...props}
              disabled={upload.isPending}
              value={existingOne?.id ?? ''}
              onChange={(event) =>
                choose(existing.find((item) => item.id === event.target.value) ?? null)
              }
            >
              <option value="">{t('wiki.live.insert.noneChosen')}</option>
              {existing.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.filename}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      <LoadMore
        hasMore={list.hasMore}
        loading={list.loadingMore}
        onLoad={list.loadMore}
        error={list.moreError}
      />
      {list.isError && (
        <p role="status" className="text-sm text-muted-foreground">
          {t('wiki.live.insert.listFailed')}
        </p>
      )}
      {kind === 'image' && chosen && (
        <Field label={t('wiki.live.insert.image.alt')} hint={t('wiki.live.insert.image.altHint')}>
          {(props) => (
            <Input
              {...props}
              value={alt ?? nameWithoutEnding(name)}
              onChange={(event) => setAlt(event.target.value)}
            />
          )}
        </Field>
      )}
      {tried && !chosen && (
        <p role="alert" className="text-sm text-destructive">
          {t('wiki.live.insert.missing')}
        </p>
      )}
      <WikiError error={upload.error} />
      {readOnly && (
        <p role="status" className="text-sm">
          {t('wiki.live.insert.readOnly')}
        </p>
      )}
      <FormActions>
        <Button type="button" variant="outline" disabled={upload.isPending} onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={readOnly || upload.isPending}>
          {t(upload.isPending ? 'wiki.live.insert.uploading' : 'wiki.live.insert.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

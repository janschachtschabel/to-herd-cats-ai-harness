import { Bot, BotOff, Copy, Paperclip, Trash2, Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useSetAttachmentAiLock } from '@/features/ai/lockQueries'
import { AiLockBadge } from '@/features/ai/policy/AiLockBadge'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { When } from '@/features/shared/When'
import { ErrorState, LoadMore } from '@/features/shared/states'
import type { Attachment, WikiPage } from '@/lib/api'
import { copyText } from '@/lib/clipboard'
import { formatBytes } from '@/lib/format'
import { useWiki } from '../WikiContext'
import { WikiError } from '../WikiError'
import { ConversionActions, ConversionState } from './ConversionState'
import { attachmentMarkdown } from './markdown'
import { useAttachments, useDeleteAttachment, useUploadAttachment } from './queries'

export function Attachments({ page }: { page: WikiPage }) {
  const { t, i18n } = useTranslation()
  const { abilities } = useWiki()
  const aiLock = useSetAttachmentAiLock(page.id)
  const canLockAi = abilities.moderate // governance: `page.moderate`, no `ai.use` needed
  const list = useAttachments(page.id)
  const upload = useUploadAttachment(page.id)
  const remove = useDeleteAttachment(page.id)
  const input = useRef<HTMLInputElement>(null)
  const [deleting, setDeleting] = useState<Attachment | null>(null)
  const [copied, setCopied] = useState<{ id: string; ok: boolean } | null>(null)

  async function copy(attachment: Attachment) {
    setCopied({ id: attachment.id, ok: await copyText(attachmentMarkdown(attachment)) })
  }

  return (
    <section aria-labelledby="attachments-heading" className="mt-10 border-t pt-6">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 id="attachments-heading" className="flex items-center gap-2 text-base font-semibold">
          <Paperclip aria-hidden className="size-4" />
          {t('wiki.attachments.title')}
        </h3>
        {abilities.edit && (
          <>
            <input
              ref={input}
              type="file"
              className="sr-only"
              tabIndex={-1}
              aria-label={t('wiki.attachments.upload')}
              onChange={(event) => {
                const file = event.target.files?.[0]
                if (file) upload.mutate(file)
                event.target.value = ''
              }}
            />
            <Button
              variant="outline"
              size="sm"
              disabled={upload.isPending}
              onClick={() => input.current?.click()}
            >
              <Upload aria-hidden />
              {upload.isPending ? t('wiki.attachments.uploading') : t('wiki.attachments.upload')}
            </Button>
          </>
        )}
      </div>
      <WikiError error={upload.error} />
      <WikiError error={aiLock.error} />
      {list.isError ? (
        <ErrorState error={list.error} onRetry={() => void list.refetch()} />
      ) : list.isPending ? null : list.items.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('wiki.attachments.empty')}</p>
      ) : (
        <ul className="flex flex-col divide-y rounded-lg border">
          {list.items.map((attachment) => (
            <li key={attachment.id} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
              <div className="min-w-0 basis-full sm:flex-1 sm:basis-64">
                <a
                  href={attachment.url}
                  download
                  className="block truncate font-medium hover:underline"
                >
                  {attachment.filename}
                </a>
                <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-muted-foreground">
                  <span>
                    {formatBytes(attachment.size, i18n.language)} ·{' '}
                    <When at={attachment.created_at} />
                  </span>
                  <ConversionState attachment={attachment} />
                </div>
              </div>
              {attachment.no_ai && <AiLockBadge moderates={canLockAi} />}
              <ConversionActions attachment={attachment} page={page} canEdit={abilities.edit} />
              <Button
                variant="ghost"
                size="icon-sm"
                aria-label={t('wiki.attachments.copyNamed', { name: attachment.filename })}
                onClick={() => void copy(attachment)}
              >
                <Copy aria-hidden />
              </Button>
              {copied?.id === attachment.id && (
                <span role="status" className="min-w-0 text-xs text-muted-foreground">
                  {copied.ok ? (
                    t('wiki.attachments.copied')
                  ) : (
                    <>
                      {t('states.copyFailed')}{' '}
                      <code className="break-all select-all">{attachmentMarkdown(attachment)}</code>
                    </>
                  )}
                </span>
              )}
              {canLockAi && (
                <Button
                  variant="ghost"
                  size="icon-sm"
                  disabled={aiLock.isPending}
                  aria-label={t(attachment.no_ai ? 'ai.lock.unlockFile' : 'ai.lock.lockFile', {
                    name: attachment.filename,
                  })}
                  onClick={() => aiLock.mutate(attachment)}
                >
                  {attachment.no_ai ? <Bot aria-hidden /> : <BotOff aria-hidden />}
                </Button>
              )}
              {abilities.edit && (
                <Button
                  variant="ghost"
                  size="icon-sm"
                  aria-label={t('wiki.attachments.deleteNamed', { name: attachment.filename })}
                  onClick={() => setDeleting(attachment)}
                >
                  <Trash2 aria-hidden />
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={list.hasMore}
        loading={list.loadingMore}
        error={list.moreError}
        onLoad={list.loadMore}
      />
      {abilities.edit && (
        <ConfirmDialog
          open={deleting !== null}
          title={t('wiki.attachments.deleteTitle')}
          text={t('wiki.attachments.deleteText', { name: deleting?.filename ?? '' })}
          confirmLabel={t('actions.delete')}
          destructive
          pending={remove.isPending}
          error={remove.error}
          errorView={<WikiError error={remove.error} />}
          onOpenChange={(open) => !open && setDeleting(null)}
          onConfirm={() =>
            deleting && remove.mutate(deleting.id, { onSuccess: () => setDeleting(null) })
          }
        />
      )}
    </section>
  )
}

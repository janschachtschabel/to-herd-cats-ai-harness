import { CircleAlert, FileCheck, FileText, Loader2, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { makesPages } from '@/features/shared/pageRights'
import { useSpaces } from '@/features/spaces/queries'
import type { Attachment, WikiPage } from '@/lib/api'
import { WikiError } from '../WikiError'
import { AsPageDialog } from './AsPageDialog'
import { failureKey, stateLabel } from './conversion'
import { MarkdownPreviewDialog } from './MarkdownPreviewDialog'
import { useRetryConversion } from './queries'

/** A file's conversion in words beside a sign (never colour alone); a failure names
 *  its cause. Nothing for a file that is not converted. */
export function ConversionState({ attachment }: { attachment: Attachment }) {
  const { t } = useTranslation()
  const conversion = attachment.conversion
  const label = stateLabel(conversion)
  if (!conversion || !label) return null
  const failure = failureKey(conversion)
  const Icon =
    conversion.state === 'queued' ? Loader2 : conversion.state === 'done' ? FileCheck : CircleAlert
  return (
    <span className="flex basis-full flex-wrap items-center gap-1.5 text-xs text-muted-foreground">
      <Icon
        aria-hidden
        className={
          conversion.state === 'failed'
            ? 'size-3.5 text-destructive'
            : conversion.state === 'queued'
              ? 'size-3.5 motion-safe:animate-spin'
              : 'size-3.5'
        }
      />
      <span>{t(label)}</span>
      {failure && <span>{t(failure)}</span>}
    </span>
  )
}

type Open = 'preview' | 'page' | null

/** What a converted file offers: „Vorschau“ (done; the text asked only once opened),
 *  „Als Seite anlegen“ (done, with a space where she makes pages) and „Neu umwandeln“
 *  (failed, with the page's edit right). The server judges each again. */
export function ConversionActions({
  attachment,
  page,
  canEdit,
}: {
  attachment: Attachment
  page: WikiPage
  canEdit: boolean
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<Open>(null)
  const retry = useRetryConversion(page.id)
  const pageSpaces = useSpaces().items.filter((space) => makesPages(space.my_role))
  const state = attachment.conversion?.state
  if (!state) return null
  const name = attachment.filename
  return (
    <>
      {state === 'done' && (
        <Button
          variant="ghost"
          size="sm"
          aria-label={t('wiki.attachments.conversion.previewNamed', { name })}
          onClick={() => setOpen('preview')}
        >
          <FileText aria-hidden />
          {t('wiki.attachments.conversion.preview')}
        </Button>
      )}
      {state === 'done' && pageSpaces.length > 0 && (
        <Button
          variant="ghost"
          size="sm"
          aria-label={t('wiki.attachments.conversion.asPageNamed', { name })}
          onClick={() => setOpen('page')}
        >
          {t('wiki.attachments.conversion.asPage')}
        </Button>
      )}
      {state === 'failed' && canEdit && (
        <Button
          variant="ghost"
          size="sm"
          disabled={retry.isPending}
          aria-label={t('wiki.attachments.conversion.retryNamed', { name })}
          onClick={() => retry.mutate(attachment)}
        >
          <RefreshCw aria-hidden />
          {t('wiki.attachments.conversion.retry')}
        </Button>
      )}
      {retry.error ? (
        <div className="basis-full">
          <WikiError error={retry.error} />
        </div>
      ) : null}
      <MarkdownPreviewDialog
        attachment={attachment}
        spaceId={page.space_id}
        open={open === 'preview'}
        onOpenChange={(next) => setOpen(next ? 'preview' : null)}
      />
      {pageSpaces.length > 0 && (
        <AsPageDialog
          attachment={attachment}
          page={page}
          spaces={pageSpaces}
          open={open === 'page'}
          onOpenChange={(next) => setOpen(next ? 'page' : null)}
        />
      )}
    </>
  )
}

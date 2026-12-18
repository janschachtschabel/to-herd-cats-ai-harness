import { useTranslation } from 'react-i18next'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useDialogFocus } from '@/features/shared/dialogFocus'
import { ErrorState, LoadingState } from '@/features/shared/states'
import type { Attachment } from '@/lib/api'
import { MarkdownContent } from '../MarkdownContent'
import { useAttachmentMarkdown } from './queries'

/** „Vorschau“: a converted file's Markdown, asked only once opened, rendered as a page
 *  is (`MarkdownContent`: no raw HTML, safe links), but wiki links stay text (no
 *  lookup) and images load only from this app (plan M5 rest, Review Focus 5). The
 *  body, and with it the query, lives only while open: closed, nothing of the text is
 *  kept, and reopening asks anew (RA6-4). */
export function MarkdownPreviewDialog({
  attachment,
  spaceId,
  open,
  onOpenChange,
}: {
  attachment: Attachment
  spaceId: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const focus = useDialogFocus()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-3xl" {...focus}>
        <DialogHeader>
          <DialogTitle className="break-words">
            {t('wiki.attachments.conversion.previewTitle', { name: attachment.filename })}
          </DialogTitle>
          <DialogDescription>
            {t('wiki.attachments.conversion.previewDescription')}
          </DialogDescription>
        </DialogHeader>
        {open && <PreviewBody attachmentId={attachment.id} spaceId={spaceId} />}
      </DialogContent>
    </Dialog>
  )
}

function PreviewBody({ attachmentId, spaceId }: { attachmentId: string; spaceId: string }) {
  const { t } = useTranslation()
  const text = useAttachmentMarkdown(attachmentId)
  const shown = text.data
  return text.isError ? (
    <ErrorState error={text.error} onRetry={() => void text.refetch()} />
  ) : !shown ? (
    <LoadingState />
  ) : shown.markdown === null ? (
    <p role="status" className="text-sm">
      {t('wiki.attachments.conversion.notReady')}
    </p>
  ) : (
    <>
      {shown.truncated && (
        <p role="note" className="text-sm text-muted-foreground">
          {t('wiki.attachments.conversion.previewTruncated')}
        </p>
      )}
      <MarkdownContent
        spaceId={spaceId}
        markdown={shown.markdown}
        localImagesOnly
        headingIds={false}
      />
    </>
  )
}

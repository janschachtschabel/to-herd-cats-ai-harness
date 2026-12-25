import type { Attachment } from '@/lib/api'

const IMAGE = /^image\/(png|jpeg|gif|webp)$/

/** Whether a page shows the attachment as a picture (else it links the file). */
export const isImage = (attachment: Attachment) => IMAGE.test(attachment.mime)

/** The address a page loads an attached picture from. */
export const imageSource = (attachment: Attachment) => `${attachment.url}?inline=1`

/** The Markdown that shows (images) or links (other files) the attachment in a page. */
export function attachmentMarkdown(attachment: Attachment): string {
  const name = attachment.filename.replace(/[[\]]/g, '')
  return isImage(attachment)
    ? `![${name}](${imageSource(attachment)})`
    : `[${name}](${attachment.url})`
}

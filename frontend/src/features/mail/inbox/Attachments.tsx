import { Download } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { formatBytes } from '@/lib/format'
import { attachmentUrl, type Mail } from '../queries'

/** A mail's attachments as downloads (each scanned by the server before it is sent;
 *  served as `application/octet-stream`, never shown in the page). */
export function Attachments({ mailboxId, mail }: { mailboxId: string; mail: Mail }) {
  const { t, i18n } = useTranslation()
  if (mail.attachments.length === 0) return null
  return (
    <section className="flex flex-col gap-1">
      <h3 className="text-sm font-medium">{t('mail.attachments.title')}</h3>
      <ul className="flex flex-col gap-1">
        {mail.attachments.map((attachment) => {
          const name =
            attachment.filename || t('mail.attachments.unnamed', { index: attachment.index + 1 })
          return (
            <li key={attachment.index}>
              <a
                href={attachmentUrl(mailboxId, mail.remote_id, attachment.index)}
                download
                rel="noopener"
                className="inline-flex items-center gap-1 text-sm underline underline-offset-2"
              >
                <Download className="size-3.5" aria-hidden />
                {t('mail.attachments.download', {
                  name,
                  size: formatBytes(attachment.size, i18n.language),
                })}
              </a>
            </li>
          )
        })}
      </ul>
      <p className="text-xs text-muted-foreground">{t('mail.attachments.scanned')}</p>
    </section>
  )
}

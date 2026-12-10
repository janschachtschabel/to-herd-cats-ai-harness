import { useTranslation } from 'react-i18next'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { formatBytes, formatDateTime } from '@/lib/format'
import { useLinkDetails, type DriveLink } from '../queries'

/** A link's details at Google, asked when opened (counted). Without access the answer
 *  is the same whether no connection of hers opens the file or it is gone: so are the
 *  words. Google's name today shows only to her and never changes the stored title. */
export function Details({ link }: { link: DriveLink }) {
  const { t, i18n } = useTranslation()
  const details = useLinkDetails(link.id, { enabled: true })
  if (details.isPending) return <LoadingState rows={1} />
  if (details.isError) {
    return <ErrorState error={details.error} onRetry={() => void details.refetch()} />
  }
  const file = details.data.file
  if (!details.data.access || !file) {
    return (
      <p role="status" className="text-sm text-muted-foreground">
        {t('drive.details.noAccess')}
      </p>
    )
  }
  return (
    <dl role="status" className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
      {file.name !== link.title && (
        <>
          <dt className="text-muted-foreground">{t('drive.details.nameNow')}</dt>
          <dd className="break-words">{file.name}</dd>
        </>
      )}
      <dt className="text-muted-foreground">{t('drive.details.type')}</dt>
      <dd className="break-all">{file.is_folder ? t('drive.kind.folder') : file.mime}</dd>
      {file.size !== null && (
        <>
          <dt className="text-muted-foreground">{t('drive.details.size')}</dt>
          <dd>{formatBytes(file.size, i18n.language)}</dd>
        </>
      )}
      {file.modified && (
        <>
          <dt className="text-muted-foreground">{t('drive.details.modified')}</dt>
          <dd>{formatDateTime(file.modified, i18n.language)}</dd>
        </>
      )}
    </dl>
  )
}

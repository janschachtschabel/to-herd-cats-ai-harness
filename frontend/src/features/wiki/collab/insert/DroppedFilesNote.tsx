import { useTranslation } from 'react-i18next'
import { WikiError } from '../../WikiError'
import type { useDroppedFiles } from './useDroppedFiles'

/** What becomes of files dropped into the text: under way, refused, or uploaded only. */
export function DroppedFilesNote({
  files,
}: {
  files: Pick<ReturnType<typeof useDroppedFiles>, 'uploading' | 'error' | 'left'>
}) {
  const { t } = useTranslation()
  if (!files.uploading && !files.error && !files.left) return null
  return (
    <div className="flex flex-col gap-2 border-b px-4 py-2 text-sm">
      {files.uploading && (
        <p role="status" className="break-all">
          {t('wiki.live.insert.dropped', { name: files.uploading })}
        </p>
      )}
      {files.left && <p role="status">{t('wiki.live.insert.notInserted')}</p>}
      <WikiError error={files.error} />
    </div>
  )
}

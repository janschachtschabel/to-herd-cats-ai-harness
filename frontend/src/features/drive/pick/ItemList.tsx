import { FileText, Folder } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import type { DriveItem } from '../queries'

export interface Listed {
  items: DriveItem[]
  truncated: boolean
  isPending: boolean
  isError: boolean
  error: unknown
  moreError: unknown
  refetch: () => unknown
  hasMore: boolean
  loadingMore: boolean
  loadMore: () => void
}

/** A listing at Google: folders open with a button (keyboard as any button), each item
 *  carries what its caller offers (`actions`), and a listing Google left incomplete
 *  says so. Without `onOpenFolder` (the deepest level one may walk, review M11 R7-3)
 *  folders are plain rows with their link to Google, and the list says why. */
export function ItemList({
  listed,
  onOpenFolder,
  actions,
}: {
  listed: Listed
  onOpenFolder?: (folder: DriveItem) => void
  actions?: (item: DriveItem) => ReactNode
}) {
  const { t } = useTranslation()
  if (listed.isPending) return <LoadingState rows={2} />
  if (listed.isError) {
    return <ErrorState error={listed.error} onRetry={() => void listed.refetch()} />
  }
  return (
    <div className="flex flex-col gap-2">
      {listed.items.length === 0 ? (
        <p role="status" className="text-sm text-muted-foreground">
          {t('drive.pick.empty')}
        </p>
      ) : (
        <ul className="flex flex-col divide-y rounded-md border">
          {listed.items.map((item) => (
            <li key={item.id} className="flex flex-wrap items-center gap-2 px-3 py-1.5 text-sm">
              {item.kind === 'folder' && onOpenFolder ? (
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-auto min-w-0 flex-1 justify-start px-1 py-0.5 font-normal"
                  onClick={() => onOpenFolder(item)}
                >
                  <Folder aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                  <span className="truncate">{item.name}</span>
                </Button>
              ) : (
                <span className="flex min-w-0 flex-1 items-center gap-2 px-1">
                  {item.kind === 'folder' ? (
                    <Folder aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                  ) : (
                    <FileText aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                  )}
                  <span className="truncate">{item.name}</span>
                </span>
              )}
              {item.kind === 'folder' && !onOpenFolder && (
                <a
                  href={item.web_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs underline underline-offset-2"
                  aria-label={t('drive.pick.openFolderAtGoogle', { name: item.name })}
                >
                  {t('drive.links.openAtGoogle')}
                </a>
              )}
              {actions?.(item)}
            </li>
          ))}
        </ul>
      )}
      {!onOpenFolder && listed.items.some((item) => item.kind === 'folder') && (
        <p className="text-xs text-muted-foreground">{t('drive.pick.deepest')}</p>
      )}
      {listed.truncated && (
        <p className="text-xs text-muted-foreground">{t('drive.pick.truncated')}</p>
      )}
      {listed.moreError && !listed.loadingMore ? (
        <ErrorState error={listed.moreError} onRetry={listed.loadMore} />
      ) : (
        <LoadMore hasMore={listed.hasMore} loading={listed.loadingMore} onLoad={listed.loadMore} />
      )}
    </div>
  )
}

/** The folders walked into, as a trail back up: the start, then each folder. */
export function Trail({
  start,
  steps,
  onBack,
}: {
  start: string
  steps: readonly { id: string; name: string }[]
  onBack: (depth: number) => void
}) {
  const { t } = useTranslation()
  if (steps.length === 0) return null
  return (
    <nav aria-label={t('drive.pick.trail')} className="flex flex-wrap items-center gap-1 text-xs">
      <Button variant="link" size="sm" className="h-auto p-0 text-xs" onClick={() => onBack(0)}>
        {start}
      </Button>
      {steps.map((step, i) => (
        <span key={step.id} className="flex items-center gap-1">
          <span aria-hidden>/</span>
          {i === steps.length - 1 ? (
            <span aria-current="location">{step.name}</span>
          ) : (
            <Button
              variant="link"
              size="sm"
              className="h-auto p-0 text-xs"
              onClick={() => onBack(i + 1)}
            >
              {step.name}
            </Button>
          )}
        </span>
      ))}
    </nav>
  )
}

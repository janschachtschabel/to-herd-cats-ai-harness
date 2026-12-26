import { FolderSync, Lock, LockOpen, MoreHorizontal, RefreshCw, Unlink } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { DriveAbilities } from '../abilities'
import type { useLinkMutations } from '../mutations'
import type { DriveLink } from '../queries'

/** What one seldom does to a link: refresh its title, read a folder's subfolders again,
 *  lock it for AI, detach it (a locked one only with `drive.moderate`). */
export function LinkMenu({
  link,
  abilities,
  editable,
  mutations: { refreshTitle, rewalk, lock },
  onDetach,
}: {
  link: DriveLink
  abilities: DriveAbilities
  editable: boolean
  mutations: Pick<ReturnType<typeof useLinkMutations>, 'refreshTitle' | 'rewalk' | 'lock'>
  onDetach: () => void
}) {
  const { t } = useTranslation()
  // A locked link leaves an editor its title, and a folder its subfolders, to refresh.
  const detachable = editable && (!link.no_ai || abilities.moderate)
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          size="icon-sm"
          variant="ghost"
          aria-label={t('drive.links.more', { title: link.title })}
        >
          <MoreHorizontal aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        {editable && (
          <DropdownMenuItem
            disabled={refreshTitle.isPending}
            onSelect={() => refreshTitle.mutate(link)}
          >
            <RefreshCw aria-hidden />
            {t('drive.links.refreshTitle')}
          </DropdownMenuItem>
        )}
        {editable && link.kind === 'folder' && (
          <DropdownMenuItem disabled={rewalk.isPending} onSelect={() => rewalk.mutate(link)}>
            <FolderSync aria-hidden />
            {t('drive.links.rewalk')}
          </DropdownMenuItem>
        )}
        {abilities.moderate && (
          <DropdownMenuItem
            disabled={lock.isPending}
            onSelect={() => lock.mutate({ link, noAi: !link.no_ai })}
          >
            {link.no_ai ? <LockOpen aria-hidden /> : <Lock aria-hidden />}
            {link.no_ai ? t('drive.links.unlock') : t('drive.links.lock')}
          </DropdownMenuItem>
        )}
        {detachable && (
          <DropdownMenuItem variant="destructive" onSelect={onDetach}>
            <Unlink aria-hidden />
            {t('drive.links.detach')}
          </DropdownMenuItem>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

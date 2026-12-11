import { HardDrive, Plus } from 'lucide-react'
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { ErrorState, LoadMore } from '@/features/shared/states'
import type { SpaceRole } from '@/lib/api'
import { driveAbilities } from '../abilities'
import { useDriveLinks } from '../queries'
import type { DriveTarget } from '../target'
import { AttachDialog } from './AttachDialog'
import { LinkRow } from './LinkRow'

/** „Google Drive“ under a page, a ticket or on a space: the files and folders linked
 *  to it. The list holds what the system stores (title, kind, the link to Google, the
 *  AI lock) and asks Google nothing; details, a folder's content and the take-over are
 *  asked only when the person opens them. `editable`: she may change the target (the
 *  page's or ticket's edit right; on a space `drive.moderate`), so she attaches and
 *  detaches. Hidden for a reader while nothing is linked. */
export function DriveLinks({
  target,
  role,
  editable,
}: {
  target: DriveTarget
  role: SpaceRole | null | undefined
  editable: boolean
}) {
  const { t } = useTranslation()
  const id = useId()
  const abilities = driveAbilities(useMe(), role)
  const links = useDriveLinks(target)
  const [attaching, setAttaching] = useState(false)
  if (!editable && !links.isPending && !links.isError && links.items.length === 0) return null
  return (
    <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <h3 id={`${id}-title`} className="flex items-center gap-2 text-base font-semibold">
          <HardDrive aria-hidden className="size-4" />
          {t(`drive.links.title.${target.kind}`)}
        </h3>
        {editable && (
          <Button variant="outline" size="sm" onClick={() => setAttaching(true)}>
            <Plus aria-hidden />
            {t('drive.links.attach')}
          </Button>
        )}
      </div>
      {links.isError ? (
        <ErrorState error={links.error} onRetry={() => void links.refetch()} />
      ) : links.items.length === 0 ? (
        <p className="text-sm text-muted-foreground" role="status">
          {links.isPending ? t('states.loading') : t('drive.links.empty')}
        </p>
      ) : (
        <ul className="flex flex-col divide-y rounded-lg border">
          {links.items.map((link) => (
            <LinkRow key={link.id} link={link} abilities={abilities} editable={editable} />
          ))}
        </ul>
      )}
      <LoadMore hasMore={links.hasMore} loading={links.loadingMore} onLoad={links.loadMore} />
      {editable && (
        <AttachDialog
          target={target}
          abilities={abilities}
          folders={links.items.filter((link) => link.kind === 'folder' && link.via_space)}
          open={attaching}
          onOpenChange={setAttaching}
        />
      )}
    </section>
  )
}

import { HardDrive, Plus } from 'lucide-react'
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { ErrorState, LoadMore } from '@/features/shared/states'
import type { SpaceRole } from '@/lib/api'
import { driveAbilities } from '../abilities'
import { useDriveLinks, type DriveLink } from '../queries'
import { spaceTarget, type DriveTarget } from '../target'
import { AttachDialog } from './AttachDialog'
import { LinkRow } from './LinkRow'

type Props = {
  target: DriveTarget
  role: SpaceRole | null | undefined
  editable: boolean
}

/** „Google Drive“ under a page, a ticket or on a space: the files and folders linked
 *  to it. The list holds what the system stores (title, kind, the link to Google, the
 *  AI lock) and asks Google nothing; details, a folder's content and the take-over are
 *  asked only when the person opens them. `editable`: she may change the target (the
 *  page's or ticket's edit right; on a space `drive.moderate`), so she detaches, and
 *  attaches while something could be attached: with `drive.connect` (Drive on, no
 *  guest), or from a folder linked through the space's connection (here or on the
 *  space). Hidden while nothing is linked and nothing could be (a reader; Drive
 *  switched off). */
export function DriveLinks(props: Props) {
  const abilities = driveAbilities(useMe(), props.role)
  // Without `drive.connect` (Drive off, or a guest) a file comes only from a folder
  // linked through the space's connection: on the target, or on the space itself.
  if (props.editable && !abilities.connect && props.target.kind !== 'space')
    return <WithSpaceFolders {...props} />
  return <Links {...props} onSpace={false} />
}

function WithSpaceFolders(props: Props) {
  const onSpace = useDriveLinks(spaceTarget(props.target.spaceId))
  return <Links {...props} onSpace={onSpace.items.some(isSpaceFolder)} />
}

const isSpaceFolder = (link: DriveLink) => link.kind === 'folder' && link.via_space

function Links({ target, role, editable, onSpace }: Props & { onSpace: boolean }) {
  const { t } = useTranslation()
  const id = useId()
  const abilities = driveAbilities(useMe(), role)
  const links = useDriveLinks(target)
  const [attaching, setAttaching] = useState(false)
  const spaceFolders = links.items.filter(isSpaceFolder)
  const canAttach = editable && (abilities.connect || onSpace || spaceFolders.length > 0)
  if (!canAttach && !links.isPending && !links.isError && links.items.length === 0) return null
  return (
    <section aria-labelledby={`${id}-title`} className="mt-8 flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <h3 id={`${id}-title`} className="flex items-center gap-2 text-base font-semibold">
          <HardDrive aria-hidden className="size-4" />
          {t(`drive.links.title.${target.kind}`)}
        </h3>
        {canAttach && (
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
      <LoadMore
        hasMore={links.hasMore}
        loading={links.loadingMore}
        error={links.moreError}
        onLoad={links.loadMore}
      />
      {canAttach && (
        <AttachDialog
          target={target}
          abilities={abilities}
          folders={spaceFolders}
          open={attaching}
          onOpenChange={setAttaching}
        />
      )}
    </section>
  )
}

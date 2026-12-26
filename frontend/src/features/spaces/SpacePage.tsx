import { Settings } from 'lucide-react'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SpaceDriveAccount } from '@/features/drive/accounts/SpaceDriveAccount'
import { PageSections } from '@/features/shared/PageSections'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { SpaceTags } from '@/features/tags/SpaceTags'
import { ticketAbilities } from '@/features/tickets/abilities'
import { StatusSettings } from '@/features/tickets/statuses/StatusSettings'
import { useWiki } from '@/features/wiki/WikiContext'
import { canEditMembers, canEditSettings } from './display'
import { useSpace } from './queries'
import { SpaceMembers } from './SpaceMembers'
import { SpaceRules } from './SpaceRules'
import { SpaceSettingsDialog } from './SpaceSettingsDialog'
import { SpaceMailboxes } from '@/features/mail/mailboxes/SpaceMailboxes'

/** Members, settings, tags and ticket statuses of a space (inside the space's layout, which shows its
 *  name and decides from `my_role` what one may do). */
export function SpacePage({ spaceId }: { spaceId: string }) {
  const { t } = useTranslation()
  const space = useSpace(spaceId)
  const { abilities } = useWiki()
  const [editing, setEditing] = useState(false)
  const sections = useRef<HTMLDivElement>(null)

  if (space.isPending) return <LoadingState />
  if (space.isError) return <ErrorState error={space.error} onRetry={() => void space.refetch()} />
  const data = space.data

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h2 className="text-xl font-semibold tracking-tight">{t('spaces.settings.page')}</h2>
          {data.description && (
            <p className="mt-1 text-sm text-muted-foreground">{data.description}</p>
          )}
        </div>
        {canEditSettings(data) && (
          <Button variant="outline" onClick={() => setEditing(true)}>
            <Settings aria-hidden />
            {t('spaces.settings.open')}
          </Button>
        )}
      </div>
      {data.team && (
        <p className="mb-1 text-sm text-muted-foreground">
          {t('spaces.belongsTo', { team: data.team.name })}
        </p>
      )}
      <SpaceRules space={data} />
      <PageSections within={sections} level="h3" />
      <div ref={sections} className="mt-4">
        <section aria-labelledby="members-heading">
          <h3 id="members-heading" className="mb-3 text-base font-semibold">
            {t('spaces.members.title')}
          </h3>
          {data.kind === 'personal' && (
            <p className="mb-3 text-sm text-muted-foreground">
              {t('spaces.members.personalFixed')}
            </p>
          )}
          <SpaceMembers spaceId={spaceId} editable={canEditMembers(data)} />
        </section>
        {abilities.moderate && <SpaceTags spaceId={spaceId} />}
        {ticketAbilities(data.my_role).manageStatuses && <StatusSettings spaceId={spaceId} />}
        <SpaceDriveAccount space={data} />
        <SpaceMailboxes space={data} />
      </div>
      {canEditSettings(data) && (
        <SpaceSettingsDialog space={data} open={editing} onOpenChange={setEditing} />
      )}
    </div>
  )
}

import { Link } from '@tanstack/react-router'
import { X } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { SaveError } from '@/features/shared/forms'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { canEditMembers } from '@/features/spaces/display'
import { useSpaces } from '@/features/spaces/queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import type { Schemas, Space, SpaceRole } from '@/lib/api'
import { useAgentSpaces } from '../adminQueries'
import { useUpdateAgent, type Agent } from '../queries'
import { useSetMembership } from './memberships'
import { SetupSection } from './SetupSection'
import { WritePolicy } from './WritePolicy'

/** The roles offered here; a space's settings offer all of them. */
const OFFERED: readonly SpaceRole[] = ['viewer', 'editor']

/** Which knowledge areas this agent sees: every open space or not, and the spaces it is
 *  a member of. A personal agent stays in its owner's own space (`fixed`). */
export function KnowledgeSection({ agent, onReload }: { agent: Agent; onReload: () => void }) {
  const { t } = useTranslation()
  const update = useUpdateAgent(agent.id)
  const fixed = Boolean(agent.owner_user_id)
  return (
    <SetupSection
      id="agent-spaces"
      title={t('agents.spaces.title')}
      hint={t(fixed ? 'agents.spaces.personalHint' : 'agents.spaces.hint')}
    >
      <HelpSwitch
        checked={agent.reads_open_spaces}
        disabled={update.isPending}
        onChange={(reads_open_spaces) =>
          update.mutate({ reads_open_spaces, version: agent.version })
        }
        label={t('agents.spaces.open')}
        help={t('agents.spaces.openHelp')}
      />
      <SaveError error={update.error} onReload={onReload} />
      <Memberships agent={agent} fixed={fixed} />
    </SetupSection>
  )
}

function Memberships({ agent, fixed }: { agent: Agent; fixed: boolean }) {
  const { t } = useTranslation()
  const members = useAgentSpaces(agent.id)
  const spaces = useSpaces()
  const change = useSetMembership(agent.id)
  const editable = fixed ? [] : spaces.items.filter(canEditMembers)
  const known = new Map(spaces.items.map((space) => [space.id, space]))
  const mine = new Set(editable.map((space) => space.id))
  const held = new Set(members.items.map((space) => space.id))
  return (
    <>
      {members.isPending ? (
        <LoadingState rows={2} />
      ) : members.isError ? (
        <ErrorState error={members.error} onRetry={() => void members.refetch()} />
      ) : members.items.length === 0 ? (
        <EmptyState
          text={t(agent.reads_open_spaces ? 'agents.spaces.empty' : 'agents.spaces.emptyClosed')}
        />
      ) : (
        <ul aria-label={t('agents.spaces.listLabel')} className="divide-y text-sm">
          {members.items.map((space) => (
            <MembershipRow
              key={space.id}
              space={space}
              known={known.get(space.id)}
              editable={mine.has(space.id)}
              pending={change.isPending}
              onRole={(role) => change.mutate({ spaceId: space.id, role })}
            />
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={members.hasMore}
        loading={members.loadingMore}
        error={members.moreError}
        onLoad={members.loadMore}
      />
      {!fixed && !members.isPending && !members.isError && (
        <AddSpace
          offered={editable.filter((space) => !held.has(space.id))}
          pending={change.isPending}
          onAdd={(spaceId, role, done) => change.mutate({ spaceId, role }, { onSuccess: done })}
        />
      )}
      {!fixed && (
        <LoadMore
          hasMore={spaces.hasMore}
          loading={spaces.loadingMore}
          error={spaces.moreError}
          onLoad={spaces.loadMore}
        />
      )}
      <SaveError error={change.error} />
    </>
  )
}

/** What a role means for an agent, in words: it reads, or reads and writes. */
function useRoleLabel() {
  const { t } = useTranslation()
  return (role: SpaceRole) =>
    role === 'viewer' || role === 'editor' ? t(`agents.spaces.roles.${role}`) : t(`roles.${role}`)
}

function MembershipRow({
  space,
  known,
  editable,
  pending,
  onRole,
}: {
  space: Schemas['AgentSpaceOut']
  /** The space as the reader's own list has it. */
  known: Space | undefined
  editable: boolean
  pending: boolean
  onRole: (role: SpaceRole | null) => void
}) {
  const { t } = useTranslation()
  const label = useRoleLabel()
  const nameOf = useSpaceName()
  const roles = OFFERED.includes(space.role) ? OFFERED : [...OFFERED, space.role]
  return (
    <li className="flex flex-wrap items-center justify-between gap-2 py-2">
      <span className="flex min-w-0 flex-wrap items-center gap-2">
        <Link
          to="/spaces/$spaceId/settings"
          params={{ spaceId: space.id }}
          className="font-medium break-words underline-offset-4 hover:underline"
        >
          {nameOf(space)}
        </Link>
        <Badge variant="outline">{t(`spaces.kinds.${space.kind}.label`)}</Badge>
      </span>
      {editable ? (
        <span className="flex items-center gap-1">
          <NativeSelect
            aria-label={t('agents.spaces.roleFor', { name: nameOf(space) })}
            value={space.role}
            disabled={pending}
            onChange={(e) => onRole(e.target.value as SpaceRole)}
          >
            {roles.map((role) => (
              <option key={role} value={role}>
                {label(role)}
              </option>
            ))}
          </NativeSelect>
          <Button
            size="icon-sm"
            variant="ghost"
            aria-label={t('agents.spaces.removeNamed', { name: nameOf(space) })}
            disabled={pending}
            onClick={() => onRole(null)}
          >
            <X aria-hidden />
          </Button>
        </span>
      ) : (
        <Badge variant="secondary">{label(space.role)}</Badge>
      )}
      {space.role !== 'viewer' && <WritePolicy held={space} space={known} />}
    </li>
  )
}

function AddSpace({
  offered,
  pending,
  onAdd,
}: {
  offered: readonly { id: string; name: string }[]
  pending: boolean
  onAdd: (spaceId: string, role: SpaceRole, done: () => void) => void
}) {
  const { t } = useTranslation()
  const label = useRoleLabel()
  const nameOf = useSpaceName()
  const [spaceId, setSpaceId] = useState('')
  const [role, setRole] = useState<SpaceRole>('viewer')
  // The one picked may have been taken in elsewhere meanwhile.
  const picked = offered.some((space) => space.id === spaceId) ? spaceId : ''
  if (offered.length === 0)
    return <p className="text-sm text-muted-foreground">{t('agents.spaces.noneOffered')}</p>
  return (
    <form
      className="flex flex-wrap items-end gap-2"
      onSubmit={(event) => {
        event.preventDefault()
        if (picked) onAdd(picked, role, () => setSpaceId(''))
      }}
    >
      <Label className="flex min-w-48 flex-1 flex-col items-start gap-1">
        {t('agents.spaces.add')}
        <NativeSelect
          className="w-full"
          value={picked}
          onChange={(e) => setSpaceId(e.target.value)}
        >
          <option value="">{t('agents.spaces.pick')}</option>
          {offered.map((space) => (
            <option key={space.id} value={space.id}>
              {nameOf(space)}
            </option>
          ))}
        </NativeSelect>
      </Label>
      <Label className="flex flex-col items-start gap-1">
        {t('agents.spaces.role')}
        <NativeSelect value={role} onChange={(e) => setRole(e.target.value as SpaceRole)}>
          {OFFERED.map((offer) => (
            <option key={offer} value={offer}>
              {label(offer)}
            </option>
          ))}
        </NativeSelect>
      </Label>
      <Button type="submit" variant="outline" disabled={!picked || pending}>
        {t('agents.spaces.addSubmit')}
      </Button>
    </form>
  )
}

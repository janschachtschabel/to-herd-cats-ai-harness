import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import { principalKey } from '@/features/directory/queries'
import { Field, SaveError } from '@/features/shared/forms'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import type { DirectoryEntry } from '@/lib/api'
import { useAddGroupMember, useGroupMembers, useRemoveGroupMember } from './queries'

export function GroupMembers({ groupId, isTeam }: { groupId: string; isTeam: boolean }) {
  const { t } = useTranslation()
  const members = useGroupMembers(groupId)
  const add = useAddGroupMember(groupId)
  const remove = useRemoveGroupMember(groupId)
  const [candidate, setCandidate] = useState<DirectoryEntry | null>(null)
  const present = new Set(
    members.items.map((m) => principalKey({ type: m.member_type, id: m.member_id })),
  )
  const words = isTeam ? 'teams.members' : 'groups.members'

  if (members.isPending) return <LoadingState rows={2} />
  if (members.isError) {
    return <ErrorState error={members.error} onRetry={() => void members.refetch()} />
  }

  const onAdd = (event: FormEvent) => {
    event.preventDefault()
    if (candidate) add.mutate(candidate.id, { onSuccess: () => setCandidate(null) })
  }

  return (
    <div className="flex flex-col gap-4">
      {members.items.length === 0 ? (
        <EmptyState text={t(`${words}.empty`)} />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{t('groups.members.name')}</TableHead>
              <TableHead className="w-0">
                <span className="sr-only">{t('common.actions')}</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {members.items.map((member) => (
              <TableRow key={member.member_id}>
                <TableCell>{member.name}</TableCell>
                <TableCell>
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={remove.isPending}
                    aria-label={t('groups.members.removeNamed', { name: member.name })}
                    onClick={() => remove.mutate(member.member_id)}
                  >
                    {t('actions.remove')}
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <LoadMore
        hasMore={members.hasMore}
        loading={members.loadingMore}
        error={members.moreError}
        onLoad={members.loadMore}
      />
      <form onSubmit={onAdd} className="flex flex-wrap items-start gap-2 rounded-lg border p-4">
        <div className="min-w-64 flex-1">
          <Field label={t('groups.members.add')} hint={t(`${words}.addHint`)}>
            {(props) => (
              <DirectoryCombobox
                control={props}
                type="user"
                selected={candidate}
                exclude={present}
                onSelect={setCandidate}
              />
            )}
          </Field>
        </div>
        {/* Beside the input, below the height of its label. */}
        <Button type="submit" className="sm:mt-5.5" disabled={!candidate || add.isPending}>
          {t('groups.members.addSubmit')}
        </Button>
      </form>
      <SaveError error={add.error ?? remove.error} />
    </div>
  )
}

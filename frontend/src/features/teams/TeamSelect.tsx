import type { ComponentProps } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { MoreFailed } from '@/features/shared/states'
import type { Schemas } from '@/lib/api'
import { useTeams } from './queries'

/** One team or none. `current` stays a choice while the list has not brought it. */
export function TeamSelect({
  none,
  current,
  value,
  onChange,
  ...control
}: Omit<ComponentProps<'select'>, 'value' | 'onChange'> & {
  /** What the empty choice says. */
  none: string
  current?: Schemas['TeamRef'] | null
  value: string | null
  onChange: (teamId: string | null) => void
}) {
  const { t } = useTranslation()
  const teams = useTeams()
  const listed = (id: string) => teams.items.some((team) => team.id === id)
  const missing = current && !listed(current.id)
  // Chosen, then deleted by somebody: said, not silently shown as none.
  const gone = value !== null && value !== current?.id && !listed(value)
  return (
    <>
      <NativeSelect
        {...control}
        value={value ?? ''}
        onChange={(event) => onChange(event.target.value || null)}
      >
        <option value="">{none}</option>
        {missing && <option value={current.id}>{current.name}</option>}
        {gone && !teams.isPending && !teams.hasMore && (
          <option value={value}>{t('teams.gone')}</option>
        )}
        {teams.items.map((team) => (
          <option key={team.id} value={team.id}>
            {team.name}
          </option>
        ))}
      </NativeSelect>
      <MoreFailed error={teams.loadingMore ? null : (teams.error ?? teams.moreError)} />
      {teams.hasMore && (
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="self-start"
          disabled={teams.loadingMore}
          onClick={teams.loadMore}
        >
          {t('teams.more')}
        </Button>
      )}
    </>
  )
}

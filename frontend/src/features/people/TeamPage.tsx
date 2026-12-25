import { Link } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useMe } from '@/features/auth/queries'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import { useTeams } from '@/features/teams/queries'
import { TeamSelect } from '@/features/teams/TeamSelect'
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { PersonAvatar } from './PersonAvatar'
import { usePeople } from './queries'
import { namesOf } from './teams'

/** The team: everybody with their picture and position; a card leads to the profile. */
export function TeamPage() {
  const { t } = useTranslation()
  const me = useMe()
  const [text, setText] = useState('')
  const q = useDebouncedValue(text.trim())
  const [teamId, setTeamId] = useState<string | null>(null)
  const teams = useTeams()
  const people = usePeople(q, teamId)
  // Away only once it is known that there are none: the choice asks for the teams itself,
  // so hiding it while they load or after a failure would ask without end.
  const noTeams = !teams.isPending && !teams.isError && teams.items.length === 0
  return (
    <div>
      <PageHeader
        title={t('people.title')}
        description={t('people.description')}
        actions={
          <Button variant="outline" asChild>
            <Link to="/profile">{t('people.introduceYourself')}</Link>
          </Button>
        }
      />
      <div className="mb-4 flex flex-wrap items-start gap-3">
        <Input
          type="search"
          className="max-w-sm"
          value={text}
          maxLength={100}
          onChange={(event) => setText(event.target.value)}
          aria-label={t('people.search')}
          placeholder={t('people.search')}
        />
        {(!noTeams || teamId !== null) && (
          <div className="flex min-w-48 flex-col gap-1.5">
            <TeamSelect
              none={t('people.allTeams')}
              aria-label={t('people.byTeam')}
              value={teamId}
              onChange={setTeamId}
            />
          </div>
        )}
      </div>
      {people.isPending ? (
        <LoadingState />
      ) : people.isError ? (
        <ErrorState error={people.error} onRetry={() => void people.refetch()} />
      ) : people.items.length === 0 ? (
        <EmptyState text={t('people.empty')} />
      ) : (
        <ul className="card-grid gap-3">
          {people.items.map((person) => (
            <li key={person.id}>
              <Link
                to="/team/$personId"
                params={{ personId: person.id }}
                className="flex items-center gap-3 rounded-lg border p-3 hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
              >
                <PersonAvatar person={person} className="size-12 text-base" />
                <span className="min-w-0">
                  <span className="block truncate font-medium">
                    {person.id === me?.user.id
                      ? t('people.you', { name: person.name })
                      : person.name}
                  </span>
                  {person.position && (
                    <span className="block truncate text-sm text-muted-foreground">
                      {person.position}
                    </span>
                  )}
                  {person.teams.length > 0 && (
                    <span className="block truncate text-xs text-muted-foreground">
                      {t('people.teams', { teams: namesOf(person.teams) })}
                    </span>
                  )}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={people.hasMore}
        loading={people.loadingMore}
        error={people.moreError}
        onLoad={people.loadMore}
      />
    </div>
  )
}

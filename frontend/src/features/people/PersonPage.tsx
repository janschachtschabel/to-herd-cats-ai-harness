import { Link, useNavigate } from '@tanstack/react-router'
import { MessageSquare, Pencil } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useMe } from '@/features/auth/queries'
import { useOpenDm } from '@/features/messaging/queries'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import { SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { PersonAvatar } from './PersonAvatar'
import { usePerson, useSeesPeople } from './queries'
import { namesOf } from './teams'

/** One person as the team sees them: picture, name, position and what they say about
 *  themselves (plain text, its line breaks kept). One's own leads to editing it. */
export function PersonPage({ personId }: { personId: string }) {
  const { t } = useTranslation()
  const meId = useMe()?.user.id
  const seesOthers = useSeesPeople()
  const person = usePerson(personId)
  const navigate = useNavigate()
  const openDm = useOpenDm()
  if (person.isPending) return <LoadingState />
  if (person.isError)
    return <ErrorState error={person.error} onRetry={() => void person.refetch()} />
  const { name, position, introduction, teams, is_active: active } = person.data
  const own = personId === meId
  const write = () =>
    openDm.mutate([personId], {
      onSuccess: (dm) =>
        void navigate({ to: '/c/$conversationId', params: { conversationId: dm.id } }),
    })
  return (
    <div>
      {seesOthers && (
        <Breadcrumbs label={t('common.breadcrumbs')} current={name}>
          <Link to="/team" activeOptions={{ exact: true }}>
            {t('people.title')}
          </Link>
        </Breadcrumbs>
      )}
      <header className="mt-4 mb-6 flex flex-wrap items-center gap-5">
        <PersonAvatar person={person.data} className="size-24 text-3xl" />
        <div className="min-w-0 flex-1 basis-48">
          <h1 className="text-xl font-semibold tracking-tight wrap-anywhere">{name}</h1>
          {position && <p className="mt-1 text-muted-foreground wrap-anywhere">{position}</p>}
          {teams.length > 0 && (
            <p className="mt-1 text-sm text-muted-foreground wrap-anywhere">
              {t('people.teams', { teams: namesOf(teams) })}
            </p>
          )}
          {!active && <p className="mt-1 text-sm text-muted-foreground">{t('people.left')}</p>}
        </div>
        {own ? (
          <Button variant="outline" asChild>
            <Link to="/profile">
              <Pencil aria-hidden />
              {t('people.edit')}
            </Link>
          </Button>
        ) : (
          active && (
            <Button variant="outline" onClick={write} disabled={openDm.isPending}>
              <MessageSquare aria-hidden />
              {t('people.message')}
            </Button>
          )
        )}
      </header>
      <SaveError error={openDm.error} />
      {active &&
        (introduction ? (
          <p className="max-w-3xl whitespace-pre-line wrap-anywhere">{introduction}</p>
        ) : (
          <p className="text-sm text-muted-foreground">
            {own ? t('people.noOwnIntroduction') : t('people.noIntroduction', { name })}
          </p>
        ))}
    </div>
  )
}

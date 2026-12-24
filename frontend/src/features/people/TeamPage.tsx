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
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { PersonAvatar } from './PersonAvatar'
import { usePeople } from './queries'

/** The team: everybody with their picture and position; a card leads to the profile. */
export function TeamPage() {
  const { t } = useTranslation()
  const me = useMe()
  const [text, setText] = useState('')
  const q = useDebouncedValue(text.trim())
  const people = usePeople(q)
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
      <Input
        type="search"
        className="mb-4 max-w-sm"
        value={text}
        maxLength={100}
        onChange={(event) => setText(event.target.value)}
        aria-label={t('people.search')}
        placeholder={t('people.search')}
      />
      {people.isPending ? (
        <LoadingState />
      ) : people.isError ? (
        <ErrorState error={people.error} onRetry={() => void people.refetch()} />
      ) : people.items.length === 0 ? (
        <EmptyState text={t('people.empty')} />
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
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

import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { EmptyState, ErrorState, LoadingState } from '@/features/shared/states'
import type { useLibrary } from './queries'
import { adoptable, byCategory, textIn } from './state'

/** The library by category: each entry's German (or English) title and summary, its
 *  state against the target in words, a box to pick it (only while the target lacks
 *  its name) and a button to read it. */
export function LibraryList({
  library,
  selected,
  onToggle,
  onPreview,
}: {
  library: ReturnType<typeof useLibrary>
  selected: ReadonlySet<string>
  onToggle: (name: string) => void
  onPreview: (name: string) => void
}) {
  const { t, i18n } = useTranslation()
  if (library.isPending) return <LoadingState />
  if (library.isError)
    return <ErrorState error={library.error} onRetry={() => void library.refetch()} />
  if (library.items.length === 0) return <EmptyState text={t('skills.library.empty')} />
  return (
    <div className="flex flex-col gap-4">
      {byCategory(library.items, i18n.language).map((group) => (
        <section key={group.category} aria-labelledby={`library-${group.category}`}>
          <h3 id={`library-${group.category}`} className="mb-1 text-sm font-semibold">
            {t(`skills.library.categories.${group.category}`)}
          </h3>
          <ul className="flex flex-col divide-y rounded-md border">
            {group.entries.map((entry) => {
              const title = textIn(entry.title, i18n.language)
              const box = `library-pick-${entry.name}`
              return (
                <li key={entry.name} className="flex items-start gap-3 p-2 text-sm">
                  <input
                    id={box}
                    type="checkbox"
                    className="mt-1"
                    disabled={!adoptable(entry)}
                    checked={selected.has(entry.name)}
                    onChange={() => onToggle(entry.name)}
                  />
                  <div className="min-w-0 flex-1">
                    <label htmlFor={box} className="font-medium">
                      {title}
                    </label>{' '}
                    {entry.state !== 'available' && (
                      <Badge variant="outline">{t(`skills.library.state.${entry.state}`)}</Badge>
                    )}
                    <p className="text-muted-foreground">{textIn(entry.summary, i18n.language)}</p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    aria-label={t('skills.library.previewOf', { title })}
                    onClick={() => onPreview(entry.name)}
                  >
                    {t('skills.library.preview')}
                  </Button>
                </li>
              )
            })}
          </ul>
        </section>
      ))}
      {library.hasMore && (
        <Button variant="outline" disabled={library.loadingMore} onClick={library.loadMore}>
          {t('actions.loadMore')}
        </Button>
      )}
    </div>
  )
}

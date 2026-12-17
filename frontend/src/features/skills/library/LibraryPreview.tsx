import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { MarkdownContent } from '@/features/wiki/MarkdownContent'
import { useLibraryEntry, useRefreshFromLibrary, type LibraryEntryDetail } from './queries'
import { textIn } from './state'

/** One shipped skill: its instructions (English, as Markdown without HTML), where it
 *  comes from and its licence. A skill of its name whose texts differ may be brought
 *  to the library's state, after asking; a stale version reloads. */
export function LibraryPreview({
  name,
  spaceId,
  onBack,
}: {
  name: string
  spaceId: string | null
  onBack: () => void
}) {
  const { t } = useTranslation()
  const entry = useLibraryEntry(name, spaceId)
  const [refreshed, setRefreshed] = useState(false)
  return (
    <div className="flex flex-col gap-3 text-sm">
      <div>
        <Button type="button" size="sm" variant="outline" onClick={onBack}>
          {t('skills.library.back')}
        </Button>
      </div>
      {entry.isPending ? (
        <LoadingState />
      ) : entry.isError ? (
        <ErrorState error={entry.error} onRetry={() => void entry.refetch()} />
      ) : (
        <Shown
          entry={entry.data}
          refreshed={refreshed}
          onRefreshed={() => setRefreshed(true)}
          onReload={() => void entry.refetch()}
        />
      )}
    </div>
  )
}

function Shown({
  entry,
  refreshed,
  onRefreshed,
  onReload,
}: {
  entry: LibraryEntryDetail
  refreshed: boolean
  onRefreshed: () => void
  onReload: () => void
}) {
  const { t, i18n } = useTranslation()
  const source = entry.source
  return (
    <article aria-labelledby="library-preview-title" className="flex flex-col gap-3">
      <header>
        <h3 id="library-preview-title" className="text-base font-semibold">
          {textIn(entry.title, i18n.language)}{' '}
          {entry.state !== 'available' && (
            <Badge variant="outline">{t(`skills.library.state.${entry.state}`)}</Badge>
          )}
        </h3>
        <p className="text-muted-foreground">{textIn(entry.summary, i18n.language)}</p>
        <p className="font-mono text-xs">{entry.name}</p>
      </header>
      {refreshed && (
        <p role="status" className="text-sm">
          {t('skills.library.refreshed')}
        </p>
      )}
      {!refreshed &&
        entry.state === 'differs' &&
        entry.skill_id &&
        entry.skill_version !== null && (
          <Refresh
            name={entry.name}
            skillId={entry.skill_id}
            version={entry.skill_version}
            onDone={onRefreshed}
            onReload={onReload}
          />
        )}
      <p className="text-xs text-muted-foreground">
        {t('skills.library.source', {
          license: source.license,
          path: source.path,
          commit: source.commit.slice(0, 12),
        })}{' '}
        <a className="underline" href={source.repository} rel="noreferrer noopener">
          {t('skills.library.sourceLink')}
        </a>
      </p>
      <p className="text-xs text-muted-foreground">{t('skills.library.english')}</p>
      <div className="rounded-md border p-3">
        <MarkdownContent spaceId="" markdown={entry.content} />
      </div>
    </article>
  )
}

function Refresh({
  name,
  skillId,
  version,
  onDone,
  onReload,
}: {
  name: string
  skillId: string
  version: number
  onDone: () => void
  onReload: () => void
}) {
  const { t } = useTranslation()
  const run = useRefreshFromLibrary(name)
  const [asking, setAsking] = useState(false)
  return (
    <Alert>
      <AlertDescription className="flex flex-col gap-2 text-foreground">
        <p>{t('skills.library.differs')}</p>
        {asking ? (
          <div className="flex flex-wrap gap-2">
            <p className="w-full">{t('skills.library.refreshQuestion')}</p>
            <Button
              size="sm"
              disabled={run.isPending}
              onClick={() => run.mutate({ skillId, version }, { onSuccess: onDone })}
            >
              {t('skills.library.refreshConfirm')}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setAsking(false)}>
              {t('actions.cancel')}
            </Button>
          </div>
        ) : (
          <div>
            <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
              {t('skills.library.refresh')}
            </Button>
          </div>
        )}
        <SaveError
          error={run.error}
          onReload={() => {
            run.reset()
            setAsking(false)
            onReload()
          }}
        />
      </AlertDescription>
    </Alert>
  )
}

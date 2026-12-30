import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { MarkdownContent } from '@/features/wiki/MarkdownContent'
import { LanguageChoice } from './LanguageChoice'
import {
  useLibraryEntry,
  useRefreshFromLibrary,
  type LibraryEntryDetail,
  type LibraryLanguage,
} from './queries'
import { StateBadge } from './StateBadge'
import { textIn } from './state'

/** One shipped skill: its instructions in the chosen language (Markdown without HTML),
 *  where it comes from and its licence. A skill of its name whose texts differ, or that
 *  was adopted in the other language, may be brought to the library's text in this one,
 *  after asking; a stale version reloads. */
export function LibraryPreview({
  name,
  spaceId,
  language,
  onLanguage,
  onBack,
}: {
  name: string
  spaceId: string | null
  language: LibraryLanguage
  onLanguage: (language: LibraryLanguage) => void
  onBack: () => void
}) {
  const { t } = useTranslation()
  const entry = useLibraryEntry(name, spaceId, language)
  const [refreshed, setRefreshed] = useState(false)
  return (
    <div className="flex flex-col gap-3 text-sm">
      <div>
        <Button type="button" size="sm" variant="outline" onClick={onBack}>
          {t('skills.library.back')}
        </Button>
      </div>
      <LanguageChoice
        value={language}
        onChange={(next) => {
          setRefreshed(false)
          onLanguage(next)
        }}
      />
      {entry.isPending ? (
        <LoadingState />
      ) : entry.isError ? (
        <ErrorState error={entry.error} onRetry={() => void entry.refetch()} />
      ) : (
        <Shown
          key={language}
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
          <StateBadge entry={entry} language={entry.language} />
        </h3>
        <p className="text-muted-foreground">{textIn(entry.summary, i18n.language)}</p>
        <p className="font-mono text-xs">{entry.name}</p>
      </header>
      {refreshed && (
        <p role="status" className="text-sm">
          {t('skills.library.refreshed')}
        </p>
      )}
      {!refreshed && holdsOther(entry) && (
        <Refresh entry={entry} onDone={onRefreshed} onReload={onReload} />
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
      <div lang={entry.language} className="rounded-md border p-3">
        <MarkdownContent spaceId="" markdown={entry.content} />
      </div>
    </article>
  )
}

type Held = LibraryEntryDetail & { skill_id: string; skill_version: number }

/** The target's active skill of this name holds another text than the one shown. */
function holdsOther(entry: LibraryEntryDetail): entry is Held {
  if (entry.skill_id === null || entry.skill_version === null) return false
  if (entry.state === 'differs') return true
  return entry.state === 'adopted' && entry.skill_language !== entry.language
}

function Refresh({
  entry,
  onDone,
  onReload,
}: {
  entry: Held
  onDone: () => void
  onReload: () => void
}) {
  const { t } = useTranslation()
  const run = useRefreshFromLibrary(entry.name)
  const [asking, setAsking] = useState(false)
  const { language, skill_id: skillId, skill_version: version } = entry
  const translated = entry.state === 'adopted'
  return (
    <Alert>
      <AlertDescription className="flex flex-col gap-2 text-foreground">
        <p>
          {translated ? t(`skills.library.otherLanguage.${language}`) : t('skills.library.differs')}
        </p>
        {asking ? (
          <div className="flex flex-wrap gap-2">
            <p className="w-full">{t('skills.library.refreshQuestion')}</p>
            <Button
              size="sm"
              disabled={run.isPending}
              onClick={() => run.mutate({ skillId, version, language }, { onSuccess: onDone })}
            >
              {translated
                ? t(`skills.library.switchConfirm.${language}`)
                : t('skills.library.refreshConfirm')}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setAsking(false)}>
              {t('actions.cancel')}
            </Button>
          </div>
        ) : (
          <div>
            <Button size="sm" variant="outline" onClick={() => setAsking(true)}>
              {translated ? t(`skills.library.switchTo.${language}`) : t('skills.library.refresh')}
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

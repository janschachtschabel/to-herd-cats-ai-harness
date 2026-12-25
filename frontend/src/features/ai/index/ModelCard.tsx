import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { formatBytes } from '@/lib/format'
import { installed, sizes } from './progress'
import { useCancelInstall, useInstallModel, useLoadModel, useRemoveModel } from './queries'

type State = Schemas['EmbeddingIndexOut']

/** The embedding model: whether this server holds it and, where the app may fetch it
 *  itself (`install.offered`: one process does everything, no HERD_MODEL_DIR), the
 *  button that installs it with what it needs and the server has, how far that is, what
 *  keeps it from beginning, the way to load it again after the app went down with it,
 *  and the way to remove it. Elsewhere the operator puts it there, and the text says so. */
export function ModelCard({ state }: { state: State }) {
  const { t, i18n } = useTranslation()
  const { install } = state
  const known = sizes(install, (bytes) => formatBytes(bytes, i18n.language))
  const heading = useHeadingAfter(
    `${install.running} ${install.load_problem === 'search.load_interrupted'}`,
  )
  return (
    <section aria-labelledby="index-model" className="rounded-lg border p-4">
      <h2 id="index-model" ref={heading} tabIndex={-1} className="font-medium">
        {t('ai.index.model')}
      </h2>
      <p className="mt-1 text-sm [overflow-wrap:anywhere]">
        <code>{state.model}</code>
      </p>
      <p className="mt-2 max-w-3xl text-sm" role="status">
        {install.running
          ? t(install.cancelling ? 'ai.index.install.cancelling' : 'ai.index.install.running')
          : state.model_present
            ? t('ai.index.present')
            : install.offered && state.model_problem === 'search.model_missing'
              ? t('ai.index.install.missing')
              : t(`ai.index.problems.${state.model_problem ?? 'search.model_missing'}`, {
                  defaultValue: t('ai.index.problems.search.model_missing'),
                })}
      </p>
      {install.load_problem ? (
        <p className="mt-2 max-w-3xl text-sm" role="alert">
          {t(`ai.index.loadProblems.${install.load_problem}`, {
            ...known,
            defaultValue: t('ai.index.loadProblems.other'),
          })}
        </p>
      ) : state.model_present ? (
        <p className="mt-2 max-w-3xl text-sm text-muted-foreground">
          {install.loading
            ? t('ai.index.install.loading')
            : state.semantic
              ? t('ai.index.semantic')
              : t('ai.index.fullTextOnly')}
        </p>
      ) : null}
      {install.offered ? <Installing state={state} known={known} /> : null}
    </section>
  )
}

/** The buttons differ while the model comes and until it is loaded again: when `now`,
 *  which of these it is, changes, the focus they
 *  took with them goes to the card's heading (WCAG 2.4.3). */
function useHeadingAfter(now: string) {
  const heading = useRef<HTMLHeadingElement>(null)
  const before = useRef(now)
  useEffect(() => {
    if (before.current === now) return
    before.current = now
    const at = document.activeElement
    if (!at || at === document.body) heading.current?.focus({ preventScroll: true })
  }, [now])
  return heading
}

function Installing({ state, known }: { state: State; known: Record<string, string> }) {
  const { t } = useTranslation()
  const { install } = state
  const start = useInstallModel()
  const cancel = useCancelInstall()
  const remove = useRemoveModel()
  const again = useLoadModel()
  const [asking, setAsking] = useState<'install' | 'remove' | null>(null)
  // Begun, perhaps by somebody else: the question is answered, also once it ends.
  if (install.running && asking) setAsking(null)
  if (install.running)
    return (
      <div className="mt-3 flex flex-col items-start gap-2">
        <progress
          className="h-2 w-full"
          max={100}
          value={installed(install)}
          aria-label={t('ai.index.install.progressLabel')}
        />
        <p className="text-sm">
          {t('ai.index.install.progress', { ...known, percent: installed(install) })}
        </p>
        <SaveError error={cancel.error} />
        <Button
          variant="outline"
          disabled={cancel.isPending || install.cancelling}
          onClick={() => cancel.mutate()}
        >
          {t('ai.index.install.cancel')}
        </Button>
      </div>
    )
  const ask = (what: 'install' | 'remove') => {
    start.reset()
    remove.reset()
    setAsking(what)
  }
  const obstacle = state.model_present ? null : install.obstacle
  return (
    <div className="mt-3 flex flex-col items-start gap-2">
      {install.error && !state.model_present ? (
        <p className="max-w-3xl text-sm text-destructive" role="alert">
          {t(`errors.${install.error}`)}
        </p>
      ) : null}
      {obstacle ? (
        <p className="max-w-3xl text-sm">{t(`ai.index.obstacles.${obstacle}`, known)}</p>
      ) : null}
      {state.model_present ? null : (
        <>
          <Button disabled={obstacle !== null} onClick={() => ask('install')}>
            {install.error ? t('ai.index.install.retry') : t('ai.index.install.start')}
          </Button>
          <p className="max-w-3xl text-sm text-muted-foreground">
            {t('ai.index.install.help', known)}
          </p>
          <ul className="text-sm text-muted-foreground">
            <li>{t('ai.index.install.disk', known)}</li>
            <li>{t('ai.index.install.memory', known)}</li>
          </ul>
        </>
      )}
      {install.load_problem === 'search.load_interrupted' ? (
        <>
          <SaveError error={again.error} />
          <Button disabled={again.isPending} onClick={() => again.mutate()}>
            {t('ai.index.install.loadAgain')}
          </Button>
        </>
      ) : null}
      {state.model_present || install.installed ? (
        <Button variant="outline" onClick={() => ask('remove')}>
          {t('ai.index.install.remove')}
        </Button>
      ) : null}
      <ConfirmDialog
        open={asking === 'install' && !state.model_present}
        title={t('ai.index.install.confirmTitle')}
        text={t('ai.index.install.confirmText', known)}
        confirmLabel={t('ai.index.install.start')}
        pending={start.isPending}
        error={start.error}
        onConfirm={() => start.mutate(undefined, { onSuccess: () => setAsking(null) })}
        onOpenChange={(open) => (open ? null : setAsking(null))}
      />
      <ConfirmDialog
        open={asking === 'remove' && (state.model_present || install.installed)}
        title={t('ai.index.install.removeTitle')}
        text={t('ai.index.install.removeText')}
        confirmLabel={t('ai.index.install.remove')}
        destructive
        pending={remove.isPending}
        error={remove.error}
        onConfirm={() => remove.mutate(undefined, { onSuccess: () => setAsking(null) })}
        onOpenChange={(open) => (open ? null : setAsking(null))}
      />
    </div>
  )
}

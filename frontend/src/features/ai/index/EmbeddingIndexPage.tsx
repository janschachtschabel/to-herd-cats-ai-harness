import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { AiAdminTabs } from '../AiAdminTabs'
import { GenerationRow } from './GenerationRow'
import { ordered } from './progress'
import { useEmbeddingIndex, useReindex } from './queries'

/** The semantic index (`ai.manage`, plan M5 rest task 11): whether this server holds the
 *  fixed embedding model, the generations with their progress, and „Neu indexieren“,
 *  which builds a new generation beside the ready one (search keeps using the ready one
 *  until the new one is done). Without the model, search is full text alone. */
export function EmbeddingIndexPage() {
  const { t } = useTranslation()
  const index = useEmbeddingIndex()
  const reindex = useReindex()
  const [asking, setAsking] = useState(false)
  const state = index.data
  const building = state?.generations.some((g) => g.state === 'building' && g.matches) ?? false
  return (
    <div>
      <PageHeader
        title={t('ai.pageTitle', { tab: t('ai.tabs.index') })}
        description={t('ai.index.description')}
      />
      <AiAdminTabs />
      <div className="flex max-w-3xl flex-col gap-6">
        {index.isPending ? (
          <LoadingState rows={2} />
        ) : index.isError || !state ? (
          <ErrorState error={index.error} onRetry={() => void index.refetch()} />
        ) : (
          <>
            <section aria-labelledby="index-model" className="rounded-lg border p-4">
              <h2 id="index-model" className="font-medium">
                {t('ai.index.model')}
              </h2>
              <p className="mt-1 text-sm [overflow-wrap:anywhere]">
                <code>{state.model}</code>
              </p>
              <p className="mt-2 text-sm" role="status">
                {state.model_present
                  ? t('ai.index.present')
                  : t(`ai.index.problems.${state.model_problem ?? 'search.model_missing'}`, {
                      defaultValue: t('ai.index.problems.search.model_missing'),
                    })}
              </p>
              {state.model_present ? (
                <p className="mt-2 text-sm text-muted-foreground">
                  {state.semantic ? t('ai.index.semantic') : t('ai.index.fullTextOnly')}
                </p>
              ) : null}
            </section>
            {state.generations.length === 0 ? (
              <p className="rounded-lg border bg-muted/40 p-3 text-sm">{t('ai.index.none')}</p>
            ) : (
              <ul
                aria-label={t('ai.index.generationsLabel')}
                className="flex flex-col divide-y rounded-lg border"
              >
                {ordered(state.generations).map((g) => (
                  <GenerationRow key={g.generation} generation={g} />
                ))}
              </ul>
            )}
            <div className="flex flex-col items-start gap-2">
              <Button
                onClick={() => {
                  reindex.reset()
                  setAsking(true)
                }}
                disabled={!state.model_present || building}
              >
                {t('ai.index.reindex')}
              </Button>
              <p className="text-sm text-muted-foreground">
                {building
                  ? t('ai.index.reindexBusy')
                  : state.model_present
                    ? t('ai.index.reindexHelp')
                    : t('ai.index.reindexNoModel')}
              </p>
            </div>
            <ConfirmDialog
              open={asking}
              title={t('ai.index.confirmTitle')}
              text={t('ai.index.confirmText')}
              confirmLabel={t('ai.index.reindex')}
              pending={reindex.isPending}
              error={reindex.error}
              onConfirm={() => reindex.mutate(undefined, { onSuccess: () => setAsking(false) })}
              onOpenChange={setAsking}
            />
          </>
        )}
      </div>
    </div>
  )
}

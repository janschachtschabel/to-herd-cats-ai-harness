import { useTranslation } from 'react-i18next'
import type { Schemas } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { percent } from './progress'

/** One generation of the index: its state, the model that builds it and, while it
 *  builds, how far it is (a progress bar with its numbers in words). */
export function GenerationRow({ generation }: { generation: Schemas['GenerationOut'] }) {
  const { t, i18n } = useTranslation()
  const done = percent(generation)
  const counts = {
    done: generation.jobs_done.toLocaleString(i18n.language),
    total: generation.jobs_total.toLocaleString(i18n.language),
  }
  const building = generation.state === 'building'
  return (
    <li className="flex flex-col gap-2 p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-medium">
          {t('ai.index.generation', { number: generation.generation })}
          {' · '}
          {t(`ai.index.states.${generation.state}`)}
        </h3>
        <span className="text-sm text-muted-foreground">
          {building
            ? t('ai.index.startedAt', {
                when: formatDateTime(generation.created_at, i18n.language),
              })
            : generation.ready_at
              ? t('ai.index.readyAt', {
                  when: formatDateTime(generation.ready_at, i18n.language),
                })
              : null}
        </span>
      </div>
      <p className="text-sm text-muted-foreground">
        <code>{generation.model}</code>
        {generation.matches ? null : <> · {t('ai.index.otherModel')}</>}
      </p>
      {building ? (
        <div className="flex flex-col gap-1">
          <progress
            className="h-2 w-full"
            max={100}
            value={done}
            aria-label={t('ai.index.progressLabel', { number: generation.generation })}
          />
          <p className="text-sm">{t('ai.index.progress', { ...counts, percent: done })}</p>
        </div>
      ) : (
        <p className="text-sm">{t('ai.index.sources', { count: generation.jobs_total })}</p>
      )}
    </li>
  )
}

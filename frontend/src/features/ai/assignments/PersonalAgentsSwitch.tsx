import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { SaveError } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { useSetPersonalAgents } from '../assignmentQueries'

/** Whether people with AI may make personal agents. Off, nobody makes new ones and the
 *  existing ones stop answering (they are kept). Saves at the overview's version. */
export function PersonalAgentsSwitch({
  overview,
  onSaved,
  onReload,
}: {
  overview: Schemas['AssignmentsOut']
  /** Absent while the overview is newer than what the edited parts were read at. */
  onSaved?: (now: Schemas['AssignmentsOut']) => void
  onReload: () => void
}) {
  const { t } = useTranslation()
  const save = useSetPersonalAgents()
  const id = useId()
  return (
    <section aria-labelledby={`${id}-heading`} className="flex flex-col gap-3">
      <div>
        <h2 id={`${id}-heading`} className="font-semibold">
          {t('ai.assignments.personal.title')}
        </h2>
        <p id={`${id}-hint`} className="text-sm text-muted-foreground">
          {t('ai.assignments.personal.hint')}
        </p>
      </div>
      <label htmlFor={id} className="flex items-center gap-2 text-sm">
        <input
          id={id}
          type="checkbox"
          className="size-4 accent-primary"
          aria-describedby={`${id}-hint`}
          checked={overview.personal_agents}
          disabled={save.isPending}
          onChange={(event) =>
            save.mutate(
              { enabled: event.target.checked, version: overview.version },
              { onSuccess: onSaved },
            )
          }
        />
        {t('ai.assignments.personal.label')}
      </label>
      <p role="status" className="text-xs text-muted-foreground">
        {overview.personal_agents
          ? t('ai.assignments.personal.on')
          : t('ai.assignments.personal.off')}
      </p>
      <SaveError
        error={save.error}
        onReload={() => {
          save.reset()
          onReload()
        }}
      />
    </section>
  )
}

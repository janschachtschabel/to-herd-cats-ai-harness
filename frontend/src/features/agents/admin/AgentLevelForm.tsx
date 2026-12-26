import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { HelpRadio } from '@/features/shared/help/HelpRadio'
import { useTypedVersion } from '@/features/shared/opened'
import { useSetAgentLevel } from '../adminQueries'
import { LEVELS, offeredLevels } from '../levels'

/** The agent's autonomy level, each in plain words. Only the levels the API lets this
 *  person give are offered (`max_level`); a refusal (`agent.level_denied`) is put
 *  into words by the save error. Saves with the agent's version (409: reload). */
export function AgentLevelForm({
  agentId,
  level,
  maxLevel,
  version,
  onReload,
  withheldNote,
  explainKey = 'agents.level.explain',
}: {
  agentId: string
  level: number
  maxLevel: number
  version: number
  onReload: () => void
  /** Why higher levels are not offered (default: who may give level 3). */
  withheldNote?: string
  /** Where each level's plain words are (an external agent's differ). */
  explainKey?: 'agents.level.explain' | 'agents.external.levels'
}) {
  const { t } = useTranslation()
  const save = useSetAgentLevel(agentId)
  const live = { value: level, version }
  // A choice is saved at the version it was made at, so another admin's change meanwhile
  // is a conflict, never overwritten unseen (AU5-6); once told, it stands against that one.
  const [choice, setChoice] = useState<{ level: number; opened: typeof live } | null>(null)
  const chosen = choice?.level ?? level
  const choose = (value: number) =>
    setChoice({ level: value, opened: choice && chosen !== level ? choice.opened : live })
  const base = useTypedVersion(choice?.opened ?? live, live, save.error)
  const offered = offeredLevels(maxLevel, level)
  const withheld = LEVELS.some((l) => !offered.includes(l))

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const settle = (saved: { level: number; version: number }) =>
      setChoice((now) => {
        if (!now || now.level === chosen) return null // else chosen while it was saved
        return { level: now.level, opened: { value: saved.level, version: saved.version } }
      })
    save.mutate({ level: chosen, version: base }, { onSuccess: settle })
  }

  return (
    <form onSubmit={submit}>
      <fieldset className="flex flex-col gap-3 rounded-lg border p-4">
        <legend className="px-1 text-base font-semibold">{t('agents.level.title')}</legend>
        <p className="text-sm text-muted-foreground">{t('agents.level.hint')}</p>
        <div className="flex flex-col gap-2">
          {offered.map((value) => (
            <HelpRadio
              key={value}
              name="agent-level"
              checked={chosen === value}
              onChange={() => choose(value)}
              label={t(`agents.level.names.${value}`)}
              help={t(`${explainKey}.${value}`)}
            />
          ))}
        </div>
        {withheld && (
          <p className="text-xs text-muted-foreground">
            {withheldNote ?? t('agents.level.withheld')}
          </p>
        )}
        <SaveError error={save.error} onReload={onReload} />
        <div>
          <Button type="submit" size="sm" disabled={save.isPending || chosen === level}>
            {t('agents.level.save')}
          </Button>
        </div>
      </fieldset>
    </form>
  )
}

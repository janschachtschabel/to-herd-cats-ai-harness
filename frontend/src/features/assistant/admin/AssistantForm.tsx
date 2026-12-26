import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Textarea } from '@/components/ui/textarea'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, SaveError } from '@/features/shared/forms'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import { useTypedVersion } from '@/features/shared/opened'
import { SetupSection } from '@/features/agents/setup/SetupSection'
import { bodySchema } from '@/lib/schemas'
import type { AreaState, Mode } from '../queries'
import { useSaveAssistantSettings, type AssistantSettings } from './queries'
import { changedAreas, differing, typedSince, valueOf, type SettingsValue } from './settings'

const LABELS: Record<string, string> = {
  enabled: 'assistant.admin.enabled',
  name: 'assistant.admin.name',
  instructions: 'assistant.admin.instructions',
}

/** Whether there is a chat, what it is called and told, and what it may do. */
export function AssistantForm({
  settings,
  onReload,
}: {
  settings: AssistantSettings
  onReload: () => void
}) {
  const { t } = useTranslation()
  const save = useSaveAssistantSettings()
  const live = { value: valueOf(settings, t('assistant.title')), version: settings.version }
  // What is typed, and over what it was typed (`shared/opened.ts`).
  const [draft, setDraft] = useState<{ value: SettingsValue; opened: typeof live } | null>(null)
  const opened = draft?.opened ?? live
  const value = draft?.value ?? live.value
  const version = useTypedVersion(opened, live, save.error)
  const first = settings.version === 0
  const changes = differing(opened.value, value)
  const change = (patch: Partial<SettingsValue>) =>
    setDraft({ value: { ...value, ...patch }, opened: changes.length > 0 ? opened : live })
  // A field nobody touched here goes out as it stands now, not as it stood when opened.
  const now = <K extends 'enabled' | 'name' | 'instructions'>(field: K) =>
    changes.includes(field) ? value[field] : live.value[field]
  const body = {
    enabled: now('enabled'),
    name: now('name').trim(),
    instructions: now('instructions'),
    areas: changedAreas(opened.value, value, first),
    version,
  }
  const problems = bodySchema('AssistantSettingsIn').safeParse(body).error?.issues ?? []
  const problem = (field: string) => problems.find((issue) => issue.path[0] === field)?.message
  const meanwhile = changes.length > 0 ? differing(opened.value, live.value) : []
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (problems.length > 0) return
    const sent = value
    save.mutate(body, {
      // What was typed while the save was under way stays, over the row it made.
      onSuccess: (row) => {
        const saved = { value: valueOf(row, t('assistant.title')), version: row.version }
        setDraft((now) => {
          const later = now && typedSince(sent, now.value, saved.value)
          return later ? { value: later, opened: saved } : null
        })
      },
    })
  }
  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <div className="section-grid">
        <div className="flex min-w-0 flex-col gap-4">
          <SetupSection
            id="assistant-general"
            title={t('assistant.admin.general')}
            hint={t('assistant.admin.generalHint')}
          >
            <HelpSwitch
              checked={value.enabled}
              onChange={(enabled) => change({ enabled })}
              label={t('assistant.admin.enabled')}
              help={t('assistant.admin.enabledHelp')}
            />
            <Field
              label={t('assistant.admin.name')}
              hint={t('assistant.admin.nameHelp')}
              error={problem('name')}
            >
              {(props) => (
                <Input
                  {...props}
                  value={value.name}
                  onChange={(event) => change({ name: event.target.value })}
                />
              )}
            </Field>
            <Field
              label={t('assistant.admin.instructions')}
              hint={t('assistant.admin.instructionsHelp')}
              error={problem('instructions')}
            >
              {(props) => (
                <Textarea
                  {...props}
                  rows={6}
                  value={value.instructions}
                  placeholder={t('assistant.admin.instructionsExample')}
                  onChange={(event) => change({ instructions: event.target.value })}
                />
              )}
            </Field>
          </SetupSection>
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          <SetupSection
            id="assistant-areas"
            title={t('assistant.admin.areas')}
            hint={t('assistant.admin.areasHint')}
          >
            {settings.areas.map((area) => (
              <AreaField
                key={area.area}
                area={area}
                mode={value.areas[area.area] ?? ''}
                onChange={(mode) => change({ areas: { ...value.areas, [area.area]: mode } })}
              />
            ))}
          </SetupSection>
        </div>
      </div>
      <ChangedMeanwhile
        fields={meanwhile}
        labels={{
          ...LABELS,
          ...Object.fromEntries(
            settings.areas.map((a) => [`areas.${a.area}`, `assistant.areas.${a.area}.label`]),
          ),
        }}
      />
      <SaveError error={save.error} onReload={onReload} />
      <div className="flex flex-wrap items-center gap-3">
        <Button
          type="submit"
          disabled={
            (changes.length === 0 && !(first && value.enabled)) ||
            problems.length > 0 ||
            save.isPending
          }
        >
          {t('assistant.admin.save')}
        </Button>
        {save.isSuccess && !draft && (
          <p role="status" className="text-sm text-muted-foreground">
            {t('assistant.admin.saved')}
          </p>
        )}
      </div>
    </form>
  )
}

function AreaField({
  area,
  mode,
  onChange,
}: {
  area: AreaState
  mode: Mode | ''
  onChange: (mode: Mode | '') => void
}) {
  const { t } = useTranslation()
  return (
    <Field
      label={t(`assistant.areas.${area.area}.label`)}
      hint={t(`assistant.areas.${area.area}.help`)}
    >
      {(props) => (
        <NativeSelect
          {...props}
          value={mode}
          onChange={(event) => onChange(event.target.value as Mode | '')}
        >
          {(mode === '' || area.mode === null) && (
            <option value="">{t('assistant.modes.custom')}</option>
          )}
          {area.modes.map((choice) => (
            <option key={choice} value={choice}>
              {t(
                area.area === 'agents' && choice === 'write'
                  ? 'assistant.modes.on'
                  : `assistant.modes.${choice}`,
              )}
            </option>
          ))}
        </NativeSelect>
      )}
    </Field>
  )
}

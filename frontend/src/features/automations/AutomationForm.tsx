import { useNavigate } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { changedKeys } from '@/features/shared/opened'
import { useSidebarSpaces } from '@/features/spaces/queries'
import type { Space } from '@/lib/api'
import {
  checkValues,
  createBody,
  newValues,
  scheduleOf,
  updateBody,
  valuesOf,
  type AutomationValues,
  type FieldErrors,
  type Kind,
} from './form'
import { EventFields, HeartbeatFields } from './HeartbeatEventFields'
import { AgentField, PlaceFields } from './PlaceFields'
import { useOfferedChannels } from './offeredChannels'
import { placesFor, settled } from './places'
import { PresetField } from './PresetField'
import {
  useCreateAutomation,
  useReloadAutomation,
  useUpdateAutomation,
  type Automation,
} from './queries'
import { KindField, OnceFields, RecurringFields } from './ScheduleFields'
import { TermPreview } from './TermPreview'
import { viewerZone } from './zoned'

const KINDS: readonly Kind[] = ['once', 'recurring', 'heartbeat', 'event']

/** What the dialog holds: a template to start from (`PresetField`), kind, agent, place,
 *  instruction and schedule. */
export function AutomationForm({
  automation,
  space,
  eventRules,
  agent,
  onDone,
}: {
  automation?: Automation
  space: Space | null
  eventRules: boolean
  agent: AutomationValues['agent']
  onDone: () => void
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const create = useCreateAutomation()
  const update = useUpdateAutomation(automation?.id ?? '')
  const reload = useReloadAutomation(automation?.id ?? '')
  const save = automation ? update : create
  const [typed, setValues] = useState<AutomationValues>(() =>
    automation
      ? valuesOf(automation, viewerZone())
      : newValues({
          zone: viewerZone(),
          agent,
          placeType: space ? 'channel' : 'dm',
          watchSpaceId: space?.id,
        }),
  )
  const [errors, setErrors] = useState<FieldErrors>({})
  // What was changed here is judged against the automation as opened; after a 409 it
  // goes at the current version (`shared/opened.ts`, AU6-2).
  const [opened] = useState(automation)
  const [current, setCurrent] = useState(automation)
  // A rule in a channel outside its space's own page: for who manages some space.
  const spaces = useSidebarSpaces()
  const manages = eventRules || spaces.items.some((one) => one.my_role === 'admin')
  const allowed = { space, eventRules, manages }
  const change = (patch: Partial<AutomationValues>) =>
    setValues((v) => (automation ? { ...v, ...patch } : settled({ ...v, ...patch }, allowed)))
  const channels = useOfferedChannels(typed, space?.id ?? null)
  // A channel chosen for another kind and no longer offered is not chosen any more: what
  // is shown is what is checked and sent.
  const stale = !automation && !channels.some((one) => one.id === typed.conversationId)
  const values = stale ? { ...typed, conversationId: '' } : typed
  const places = placesFor(values, allowed)
  // The space an event rule listens to: the one it watches, else its place's.
  const listensTo =
    values.placeType === 'dm'
      ? values.watchSpaceId || null
      : (space?.id ?? automation?.place.space_id ?? null)
  const heartbeat = values.kind === 'heartbeat'

  /** After a stale version: the current one, what was typed kept. */
  const reloaded = async () => {
    const fresh = await reload().catch(() => null)
    if (!fresh) return // the conflict stays, and with it the button
    setCurrent(fresh)
    update.reset()
  }

  const submit = () => {
    const found = checkValues(values, automation ? 'edit' : 'create')
    setErrors(found)
    if (Object.keys(found).length > 0) return
    if (opened && current) {
      update.mutate(
        { ...updateBody(values, opened), version: current.version },
        { onSuccess: onDone },
      )
      return
    }
    create.mutate(createBody(values), {
      onSuccess: (made) => {
        onDone()
        if (made && !agent)
          void navigate({ to: '/automations/$automationId', params: { automationId: made.id } })
      },
    })
  }

  const meanwhile =
    opened && current ? changedKeys({}, updateBody(valuesOf(current, viewerZone()), opened)) : []

  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      {automation ? (
        <p className="text-sm text-muted-foreground">{t('automations.form.kindFixed')}</p>
      ) : (
        <>
          <PresetField
            values={values}
            inSpace={space !== null}
            manages={space ? eventRules : manages}
            onChange={change}
          />
          <KindField kinds={KINDS} value={values.kind} onChange={(kind) => change({ kind })} />
          <AgentField values={values} errors={errors} onChange={change} />
          <PlaceFields
            values={values}
            errors={errors}
            onChange={change}
            types={places}
            channels={channels}
            inSpace={space !== null}
          />
        </>
      )}
      <Field
        label={t(heartbeat ? 'automations.form.checklist' : 'automations.form.instruction')}
        hint={t(heartbeat ? 'automations.form.checklistHint' : 'automations.form.instructionHint')}
        error={errors.instruction}
      >
        {(props) => (
          <Textarea
            {...props}
            rows={4}
            value={values.instruction}
            onChange={(e) => change({ instruction: e.target.value })}
          />
        )}
      </Field>
      {values.kind === 'once' && <OnceFields values={values} errors={errors} onChange={change} />}
      {values.kind === 'recurring' && (
        <RecurringFields values={values} errors={errors} onChange={change} />
      )}
      {values.kind === 'heartbeat' && (
        <HeartbeatFields values={values} errors={errors} onChange={change} />
      )}
      {values.kind === 'event' && (
        <EventFields
          values={values}
          errors={errors}
          onChange={change}
          spaceId={listensTo}
          watched={automation?.watch_space}
          channel={automation?.channel}
          atTicket={automation?.place.type === 'ticket'}
        />
      )}
      {values.kind !== 'event' && <TermPreview schedule={scheduleOf(values)} />}
      <ChangedMeanwhile
        fields={meanwhile}
        labels={{
          instruction: heartbeat ? 'automations.form.checklist' : 'automations.form.instruction',
          schedule: 'automations.form.preset',
        }}
      />
      <SaveError error={save.error} onReload={automation ? () => void reloaded() : undefined} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={save.isPending}>
          {automation ? t('actions.save') : t('automations.form.create')}
        </Button>
      </FormActions>
    </form>
  )
}

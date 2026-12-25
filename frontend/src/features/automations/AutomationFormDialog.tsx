import { useNavigate } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { changedKeys } from '@/features/shared/opened'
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
  type PlaceType,
} from './form'
import { EventFields, HeartbeatFields } from './HeartbeatEventFields'
import { AgentField, PlaceFields } from './PlaceFields'
import {
  useCreateAutomation,
  useReloadAutomation,
  useUpdateAutomation,
  type Automation,
} from './queries'
import { KindField, OnceFields, RecurringFields } from './ScheduleFields'
import { TermPreview } from './TermPreview'
import { viewerZone } from './zoned'

/** Make an automation (`automation` absent; in `space` its places are the space's; an
 *  event rule may report into my DM, or, for who manages the space (`eventRules`), into
 *  a channel or ticket there; with `agent`, from that agent's page: it is
 *  chosen already and one stays there), or change one (its kind stays). */
export function AutomationFormDialog({
  open,
  onOpenChange,
  automation,
  space = null,
  eventRules = false,
  agent = null,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  automation?: Automation
  space?: Space | null
  eventRules?: boolean
  agent?: AutomationValues['agent']
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            {automation ? t('automations.form.editTitle') : t('automations.form.createTitle')}
          </DialogTitle>
          <DialogDescription>{t('automations.form.description')}</DialogDescription>
        </DialogHeader>
        {open && (
          <AutomationForm
            automation={automation}
            space={space}
            eventRules={eventRules}
            agent={agent}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

const KINDS: readonly Kind[] = ['once', 'recurring', 'heartbeat', 'event']
const PLACES: readonly PlaceType[] = ['dm', 'channel', 'ticket']
const SPACE_PLACES: readonly PlaceType[] = ['channel', 'ticket']
const WATCHING: readonly PlaceType[] = ['dm']

/** Where a kind may report to. */
function placesFor(kind: Kind, space: Space | null, eventRules: boolean): readonly PlaceType[] {
  if (kind === 'event') return space && eventRules ? PLACES : WATCHING
  return space ? SPACE_PLACES : PLACES
}

function AutomationForm({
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
  const [values, setValues] = useState<AutomationValues>(() =>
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
  const change = (patch: Partial<AutomationValues>) => setValues((v) => ({ ...v, ...patch }))
  const places = placesFor(values.kind, space, eventRules)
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
          <KindField
            kinds={KINDS}
            value={values.kind}
            onChange={(kind) => {
              const allowed = placesFor(kind, space, eventRules)
              const stays = allowed.includes(values.placeType)
              change(stays ? { kind } : { kind, placeType: allowed[0] })
            }}
          />
          <AgentField values={values} errors={errors} onChange={change} />
          <PlaceFields
            values={values}
            errors={errors}
            onChange={change}
            types={places}
            spaceId={space?.id ?? null}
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

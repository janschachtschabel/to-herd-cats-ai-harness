import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { missingLocations, withAiPolicy } from '@/features/ai/policy/policy'
import { SpaceAiPolicyFields } from '@/features/ai/policy/SpaceAiPolicyFields'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow } from '@/features/shared/opened'
import type { Schemas, Space } from '@/lib/api'
import { blankToNull, bodySchema } from '@/lib/schemas'
import { AgentWritePolicyFields } from './AgentWritePolicyFields'
import { spaceQuery, useUpdateSpace } from './queries'
import { ReviewIntervalFields } from './ReviewIntervalFields'
import { SpaceTeamField } from './SpaceTeamField'

type Values = Schemas['SpaceUpdateIn']
const schema = bodySchema('SpaceUpdateIn')

const FIELD_LABELS = {
  name: 'spaces.fields.name',
  icon: 'spaces.fields.icon',
  description: 'spaces.fields.description',
  team_id: 'spaces.fields.team',
  ai_policy: 'ai.policy.title',
  allowed_locations: 'ai.policy.title',
  agent_write_policy: 'spaces.agentWrite.title',
  review_interval_days: 'spaces.review.title',
}
/** The locations mean something only with the policy they belong to. */
const TOGETHER = [['ai_policy', 'allowed_locations']]

const valuesOf = (space: Space): Values => ({
  name: space.name,
  description: space.description,
  icon: space.icon,
  team_id: space.team?.id ?? null,
  version: space.version,
  ai_policy: space.ai_policy,
  allowed_locations: space.allowed_locations,
  agent_write_policy: space.agent_write_policy,
  review_interval_days: space.review_interval_days,
})

export function SpaceSettingsDialog({
  space,
  open,
  onOpenChange,
}: {
  space: Space
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('spaces.settings.title')}</DialogTitle>
        </DialogHeader>
        {open && <SpaceSettingsForm space={space} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

/** Saves against the version it was opened with; after a 409 the person reloads that
 *  version and saves again: what they changed, their input kept as typed. */
export function SpaceSettingsForm({ space, onDone }: { space: Space; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateSpace(space.id)
  const row = useOpenedRow(space, (r) => withAiPolicy(valuesOf(r)), TOGETHER)
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: valuesOf(space),
  })
  const errors = form.formState.errors

  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...spaceQuery(space.id), staleTime: 0 }),
      update.reset,
    )

  const onSubmit = form.handleSubmit((values) => {
    if (missingLocations(values)) {
      form.setError('allowed_locations', { message: t('ai.policy.locationsRequired') })
      return
    }
    update.mutate(row.changes(withAiPolicy(values)), { onSuccess: onDone })
  })

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      <div className="grid grid-cols-[1fr_6rem] gap-3">
        <Field label={t('spaces.fields.name')} error={errors.name?.message}>
          {(props) => <Input {...props} {...form.register('name')} />}
        </Field>
        <Field
          label={t('spaces.fields.icon')}
          hint={t('spaces.fields.iconHint')}
          error={errors.icon?.message}
        >
          {(props) => <Input {...props} {...form.register('icon', { setValueAs: blankToNull })} />}
        </Field>
      </div>
      <Field label={t('spaces.fields.description')} error={errors.description?.message}>
        {(props) => (
          <Textarea
            {...props}
            rows={3}
            {...form.register('description', { setValueAs: blankToNull })}
          />
        )}
      </Field>
      {space.kind !== 'personal' && (
        <SpaceTeamField control={form.control} name="team_id" current={space.team} />
      )}
      <SpaceAiPolicyFields form={form} />
      <AgentWritePolicyFields form={form} />
      <ReviewIntervalFields form={form} />
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={update.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

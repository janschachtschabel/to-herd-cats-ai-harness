import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { SaveError } from '@/features/shared/forms'
import { canEditSettings } from '@/features/spaces/display'
import { useUpdateSpace } from '@/features/spaces/queries'
import type { Schemas, Space } from '@/lib/api'

const POLICIES: readonly Schemas['AgentWritePolicy'][] = ['propose', 'direct']

/** Whether agents write in this space themselves or only propose (design 2026-12-30,
 *  S3): the space's own rule, for every agent in it. Who manages the space (`space`, as
 *  the reader's list has it) changes it here; anyone else reads it. */
export function WritePolicy({
  held,
  space,
}: {
  held: Schemas['AgentSpaceOut']
  space: Space | undefined
}) {
  const { t } = useTranslation()
  const update = useUpdateSpace(held.id)
  const policy = space?.agent_write_policy ?? held.agent_write_policy
  if (!space || !canEditSettings(space)) {
    return (
      <p className="text-xs text-muted-foreground">
        {t(`agents.spaces.policy.values.${policy}`)}. {t(`agents.spaces.policy.fixed.${policy}`)}
      </p>
    )
  }
  return (
    <div className="flex w-full flex-col gap-1">
      <label className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        {t('agents.spaces.policy.label')}
        <NativeSelect
          aria-label={t('agents.spaces.policy.labelFor', { name: held.name })}
          value={policy}
          disabled={update.isPending}
          onChange={(e) =>
            update.mutate({
              agent_write_policy: e.target.value as Schemas['AgentWritePolicy'],
              version: space.version,
            })
          }
        >
          {POLICIES.map((value) => (
            <option key={value} value={value}>
              {t(`agents.spaces.policy.values.${value}`)}
            </option>
          ))}
        </NativeSelect>
        <span>{t('agents.spaces.policy.all')}</span>
      </label>
      <SaveError error={update.error} />
    </div>
  )
}

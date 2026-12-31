import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { canEditSettings } from '@/features/spaces/display'
import { useReloadSpaceLists, useUpdateSpace } from '@/features/spaces/queries'
import type { Schemas, Space } from '@/lib/api'

const POLICIES: readonly Schemas['AgentWritePolicy'][] = ['propose', 'direct']

/** Whether agents write in this space themselves or only propose (design 2026-12-30,
 *  S3): the space's own rule, for every agent in it. Who manages the space (`space`, as
 *  the reader's list has it) changes it here, asked first before agents write themselves; anyone else reads it. */
export function WritePolicy({
  held,
  space,
}: {
  held: Schemas['AgentSpaceOut']
  space: Space | undefined
}) {
  const { t } = useTranslation()
  const update = useUpdateSpace(held.id)
  const reload = useReloadSpaceLists()
  const [asking, setAsking] = useState(false)
  const policy = space?.agent_write_policy ?? held.agent_write_policy
  if (!space || !canEditSettings(space)) {
    return (
      <p className="text-xs text-muted-foreground">
        {t(`agents.spaces.policy.values.${policy}`)}. {t(`agents.spaces.policy.fixed.${policy}`)}
      </p>
    )
  }
  const set = (agent_write_policy: Schemas['AgentWritePolicy']) =>
    update.mutate(
      { agent_write_policy, version: space.version },
      { onSettled: () => setAsking(false) },
    )
  // The space changed meanwhile: its row at the current version, then choose again.
  const reloaded = () => void reload().then(update.reset)
  return (
    <div className="flex w-full flex-col gap-1">
      <label className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        {t('agents.spaces.policy.label')}
        <NativeSelect
          aria-label={t('agents.spaces.policy.labelFor', { name: held.name })}
          value={policy}
          disabled={update.isPending}
          onChange={(e) => (e.target.value === 'direct' ? setAsking(true) : set('propose'))}
        >
          {POLICIES.map((value) => (
            <option key={value} value={value}>
              {t(`agents.spaces.policy.values.${value}`)}
            </option>
          ))}
        </NativeSelect>
        <span>{t('agents.spaces.policy.all')}</span>
      </label>
      <SaveError error={update.error} onReload={reloaded} />
      <ConfirmDialog
        open={asking}
        onOpenChange={setAsking}
        title={t('agents.spaces.policy.confirmTitle', { name: held.name })}
        text={t('agents.spaces.policy.confirmText')}
        confirmLabel={t('agents.spaces.policy.confirm')}
        pending={update.isPending}
        error={null}
        onConfirm={() => set('direct')}
      />
    </div>
  )
}

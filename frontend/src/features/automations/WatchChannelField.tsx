import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { useChannels } from '@/features/messaging/queries'
import { Field } from '@/features/shared/forms'
import { LoadMore } from '@/features/shared/states'
import type { Schemas } from '@/lib/api'
import type { AutomationValues } from './form'

/** Which channels of the watched space a rule about messages in my DM listens to: all,
 *  or one. One stored that the list lacks by now (archived) stays shown. */
export function WatchChannelField({
  values,
  onChange,
  channel,
}: {
  values: AutomationValues
  onChange: (patch: Partial<AutomationValues>) => void
  channel?: Schemas['NamedOut'] | null
}) {
  const { t } = useTranslation()
  const channels = useChannels()
  const offered = channels.items.filter(
    (c) => c.kind === 'channel' && !c.archived_at && c.space_id === values.watchSpaceId,
  )
  const chosen = values.watchChannelId
  const missing = chosen !== '' && !offered.some((c) => c.id === chosen)
  const name = channel?.id === chosen ? channel.name : null
  return (
    <div className="flex flex-col gap-1">
      <Field label={t('automations.form.watchChannel')}>
        {(props) => (
          <NativeSelect
            {...props}
            value={chosen}
            disabled={!values.watchSpaceId}
            onChange={(e) => onChange({ watchChannelId: e.target.value })}
          >
            <option value="">{t('automations.form.watchChannelAll')}</option>
            {missing && (
              <option value={chosen}>{name ? `#${name}` : t('automations.place.unnamed')}</option>
            )}
            {offered.map((c) => (
              <option key={c.id} value={c.id}>{`#${c.name ?? ''}`}</option>
            ))}
          </NativeSelect>
        )}
      </Field>
      <LoadMore
        hasMore={channels.hasMore}
        loading={channels.loadingMore}
        error={channels.error ?? channels.moreError}
        onLoad={channels.isError ? () => void channels.refetch() : channels.loadMore}
      />
    </div>
  )
}

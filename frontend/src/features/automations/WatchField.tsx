import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { Field } from '@/features/shared/forms'
import { LoadMore } from '@/features/shared/states'
import { useSidebarSpaces } from '@/features/spaces/queries'
import type { Schemas } from '@/lib/api'
import type { AutomationValues, FieldErrors } from './form'
import { useWatchableSpaces } from './queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'

/** The space a rule in my DM listens to: one that I and the chosen agent both read. One
 *  chosen before (stored, or the space the form was opened in) that the agent does not
 *  read stays shown and says so. */
export function WatchField({
  values,
  errors,
  onChange,
  watched,
}: {
  values: AutomationValues
  errors: FieldErrors
  onChange: (patch: Partial<AutomationValues>) => void
  watched?: Schemas['NamedOut'] | null
}) {
  const { t } = useTranslation()
  const nameOf = useSpaceName()
  const mine = useSidebarSpaces()
  const spaces = useWatchableSpaces(values.agent?.id ?? null)
  const known = values.agent !== null && !spaces.isPending && !spaces.isError
  const chosen = values.watchSpaceId
  const other = chosen !== '' && !spaces.items.some((space) => space.id === chosen)
  const found =
    mine.items.find((space) => space.id === chosen) ?? (watched?.id === chosen ? watched : null)
  const name = (found && nameOf(found)) ?? t('automations.place.unnamed')
  const unread = other && known && !spaces.hasMore
  const none = known && spaces.items.length === 0
  return (
    <div className="flex flex-col gap-1">
      <Field
        label={t('automations.form.watch')}
        hint={t(values.agent ? 'automations.form.watchHint' : 'automations.form.watchAgentFirst')}
        error={errors.watch}
      >
        {(props) => (
          <NativeSelect
            {...props}
            value={chosen}
            disabled={values.agent === null}
            onChange={(e) =>
              onChange({ watchSpaceId: e.target.value, watchChannelId: '', tagId: '' })
            }
          >
            <option value="">{t('automations.form.watchNone')}</option>
            {other && <option value={chosen}>{name}</option>}
            {spaces.items.map((space) => (
              <option key={space.id} value={space.id}>
                {nameOf(space)}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
      {(unread || none) && (
        <p role="status" className="text-xs text-amber-800 dark:text-amber-300">
          {unread
            ? t('automations.form.watchUnread', { space: name })
            : t('automations.form.watchEmpty')}
        </p>
      )}
      <LoadMore
        hasMore={spaces.hasMore}
        loading={spaces.loadingMore}
        error={spaces.error ?? spaces.moreError}
        onLoad={spaces.isError ? () => void spaces.refetch() : spaces.loadMore}
      />
    </div>
  )
}

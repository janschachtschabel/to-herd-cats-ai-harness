import { useMemo } from 'react'
import type { UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { timeZones } from '@/features/automations/zoned'
import { Field } from '@/features/shared/forms'
import type { CalendarValues } from './form'
import { ToneField } from './ToneField'

export interface SpaceChoice {
  id: string
  name: string
}

/** Name, tone and zone of a calendar; a new one also chooses its space (`spaces`: those
 *  one moderates). `namePlaceholder`: a default's worded name while it has none. */
export function CalendarFields({
  form,
  spaces,
  namePlaceholder,
}: {
  form: UseFormReturn<CalendarValues>
  spaces?: SpaceChoice[]
  namePlaceholder?: string
}) {
  const { t } = useTranslation()
  const zones = useMemo(() => timeZones(), [])
  const errors = form.formState.errors
  const color = form.watch('color')
  const zone = form.watch('time_zone')
  return (
    <>
      {spaces && (
        <Field label={t('calendar.manage.space')} error={errors.space_id?.message}>
          {(props) => (
            <NativeSelect {...props} {...form.register('space_id')}>
              {spaces.map((space) => (
                <option key={space.id} value={space.id}>
                  {space.name}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      <Field
        label={t('calendar.manage.name')}
        hint={namePlaceholder && t('calendar.manage.defaultNameHint')}
        error={errors.name?.message}
      >
        {(props) => (
          <Input
            {...props}
            autoComplete="off"
            placeholder={namePlaceholder}
            {...form.register('name')}
          />
        )}
      </Field>
      <ToneField
        value={color}
        onChange={(tone) => form.setValue('color', tone, { shouldDirty: true })}
      />
      <Field
        label={t('calendar.manage.zone')}
        hint={t('calendar.manage.zoneHint')}
        error={errors.time_zone?.message}
      >
        {(props) => (
          <NativeSelect {...props} {...form.register('time_zone')}>
            {!zones.includes(zone) && <option value={zone}>{zone}</option>}
            {zones.map((each) => (
              <option key={each} value={each}>
                {each}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
    </>
  )
}

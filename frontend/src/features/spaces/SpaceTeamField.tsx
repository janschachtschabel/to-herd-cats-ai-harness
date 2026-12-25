import { useController, type Control, type FieldPath, type FieldValues } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { usePermission } from '@/features/auth/queries'
import { Field } from '@/features/shared/forms'
import { TeamSelect } from '@/features/teams/TeamSelect'
import type { Schemas } from '@/lib/api'

/** The team a space belongs to. Choosing needs the names of the teams (`directory.read`). */
export function SpaceTeamField<Values extends FieldValues>({
  control,
  name,
  current,
}: {
  control: Control<Values>
  name: FieldPath<Values>
  current: Schemas['TeamRef'] | null
}) {
  const { t } = useTranslation()
  const { field } = useController({ control, name })
  if (!usePermission('directory.read')) return null
  return (
    <Field label={t('spaces.fields.team')} hint={t('spaces.fields.teamHint')}>
      {(props) => (
        <TeamSelect
          {...props}
          none={t('spaces.fields.teamNone')}
          current={current}
          value={field.value ?? null}
          onChange={field.onChange}
        />
      )}
    </Field>
  )
}

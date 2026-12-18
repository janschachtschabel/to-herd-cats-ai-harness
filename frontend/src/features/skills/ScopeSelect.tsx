import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { Field } from '@/features/shared/forms'
import type { Space } from '@/lib/api'
import type { Scope } from './scope'

/** Where skills belong: the organisation or one of `spaces` (and, for filtering,
 *  everywhere). Spaces come in two groups, team and open ones, then personal ones
 *  named „Persönlich: <name>“ (Task 7's SK1). */
export function ScopeSelect({
  label,
  value,
  spaces,
  withAll = false,
  hint,
  onChange,
}: {
  label: string
  hint?: string
  value: Scope
  spaces: readonly Space[]
  withAll?: boolean
  onChange: (scope: Scope) => void
}) {
  const { t } = useTranslation()
  const shared = spaces.filter((space) => space.kind !== 'personal')
  const personal = spaces.filter((space) => space.kind === 'personal')
  return (
    <Field label={label} hint={hint}>
      {(props) => (
        <NativeSelect {...props} value={value} onChange={(e) => onChange(e.target.value)}>
          {withAll && <option value="all">{t('skills.scope.all')}</option>}
          <option value="org">{t('skills.scope.org')}</option>
          {shared.length > 0 && (
            <optgroup label={t('skills.scope.sharedSpaces')}>
              {shared.map((space) => (
                <option key={space.id} value={space.id}>
                  {space.name}
                </option>
              ))}
            </optgroup>
          )}
          {personal.length > 0 && (
            <optgroup label={t('skills.scope.personalSpaces')}>
              {personal.map((space) => (
                <option key={space.id} value={space.id}>
                  {t('skills.scope.personal', { name: space.name })}
                </option>
              ))}
            </optgroup>
          )}
        </NativeSelect>
      )}
    </Field>
  )
}

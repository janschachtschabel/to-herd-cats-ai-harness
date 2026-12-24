import { useTranslation } from 'react-i18next'

/** After loading the current version: which fields someone else changed (the form
 *  still shows what one typed, and only one's own changes are sent). `labels` names
 *  each field of the body by its i18n key; a field without one is not said. */
export function ChangedMeanwhile({
  fields,
  labels,
}: {
  fields: readonly string[]
  labels: Partial<Record<string, string>>
}) {
  const { t } = useTranslation()
  const keys = fields.map((field) => labels[field]).filter((key) => key !== undefined)
  if (keys.length === 0) return null
  return (
    <p role="status" className="rounded-md border bg-muted px-3 py-2 text-sm">
      {t('forms.changedMeanwhile', { fields: [...new Set(keys)].map((key) => t(key)).join(', ') })}
    </p>
  )
}

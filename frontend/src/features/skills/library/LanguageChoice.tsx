import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { FieldHelp } from '@/features/shared/help/FieldHelp'
import type { LibraryLanguage } from './queries'

const LANGUAGES: readonly LibraryLanguage[] = ['de', 'en']

/** In which language the shipped instructions are shown and adopted. */
export function LanguageChoice({
  value,
  onChange,
}: {
  value: LibraryLanguage
  onChange: (language: LibraryLanguage) => void
}) {
  const { t } = useTranslation()
  const id = useId()
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{t('skills.library.language')}</Label>
      <NativeSelect
        id={id}
        aria-describedby={`${id}-help`}
        value={value}
        onChange={(event) => onChange(event.target.value as LibraryLanguage)}
      >
        {LANGUAGES.map((language) => (
          <option key={language} value={language}>
            {t(`skills.library.languages.${language}`)}
          </option>
        ))}
      </NativeSelect>
      <FieldHelp id={`${id}-help`}>{t('skills.library.languageHelp')}</FieldHelp>
    </div>
  )
}

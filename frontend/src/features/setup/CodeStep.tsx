import { useId, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Field, SaveError } from '@/features/shared/forms'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { HelpRadio } from '@/features/shared/help/HelpRadio'
import { setLocale, SUPPORTED_LOCALES, type Locale } from '@/lib/i18n'
import { closedMeanwhile, useCheckSetupCode } from './queries'

/** Step one: the language (at once, for the whole page) and the setup code, checked
 *  by the server before she goes on. The code field is never offered to a password
 *  manager or the browser's history (`autocomplete="off"`). */
export function CodeStep({
  code,
  onCode,
  onNext,
  onClosed,
}: {
  code: string
  onCode: (code: string) => void
  onNext: () => void
  onClosed: () => void
}) {
  const { t, i18n } = useTranslation()
  const check = useCheckSetupCode()
  const legend = useId()
  const [empty, setEmpty] = useState(false)

  function submit(event: FormEvent) {
    event.preventDefault()
    setEmpty(code.trim() === '')
    if (code.trim() === '' || check.isPending) return
    check.mutate(code, {
      onSuccess: onNext,
      onError: (error) => closedMeanwhile(error) && onClosed(),
    })
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <fieldset aria-labelledby={legend} className="flex flex-col gap-2">
        <legend id={legend} className="mb-1 text-sm font-medium">
          {t('setup.language.legend')}
        </legend>
        {SUPPORTED_LOCALES.map((locale: Locale) => (
          <HelpRadio
            key={locale}
            name="setup-language"
            value={locale}
            checked={i18n.language === locale}
            onChange={() => setLocale(locale)}
            label={<span lang={locale}>{t(`setup.language.${locale}`)}</span>}
            help={<span lang={locale}>{t(`setup.language.${locale}Help`)}</span>}
          />
        ))}
      </fieldset>
      <Field
        label={t('setup.code.label')}
        hint={t('setup.code.help')}
        error={empty ? t('validation.required') : undefined}
      >
        {(props) => (
          <Input
            {...props}
            autoComplete="off"
            autoCapitalize="characters"
            spellCheck={false}
            required
            className="font-mono"
            value={code}
            onChange={(event) => {
              onCode(event.target.value)
              setEmpty(false)
              if (check.isError) check.reset()
            }}
          />
        )}
      </Field>
      <p className="text-xs text-muted-foreground">
        <HelpLink doc="dockerServer">{t('setup.code.doc')}</HelpLink>
      </p>
      <SaveError error={check.error} />
      <div className="flex justify-end">
        <Button type="submit" disabled={check.isPending}>
          {check.isPending ? t('setup.checking') : t('setup.next')}
        </Button>
      </div>
    </form>
  )
}

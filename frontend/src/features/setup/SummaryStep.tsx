import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import type { Locale } from '@/lib/i18n'
import { setupBody, type Account } from './form'
import { closedMeanwhile, useCompleteSetup } from './queries'

/** Step three: what will be made, then „Einrichten“. A refusal stays here with the way
 *  back; a wizard someone else closed meanwhile says so (`onClosed`). The password is
 *  never shown. */
export function SummaryStep({
  code,
  account,
  locale,
  onBack,
  onDone,
  onClosed,
}: {
  code: string
  account: Account
  locale: Locale
  onBack: () => void
  onDone: () => void
  onClosed: () => void
}) {
  const { t } = useTranslation()
  const complete = useCompleteSetup()
  const body = setupBody(code, account, locale)
  // Words stay whole (`break-words`); only the address, one long word, may break anywhere.
  const rows: [string, string, string?][] = [
    [t('setup.summary.orgName'), body.org_name],
    [t('setup.summary.name'), body.name],
    [t('setup.summary.email'), body.email, '[overflow-wrap:anywhere]'],
    [t('setup.summary.timeZone'), body.time_zone ?? t('setup.summary.noZone')],
    [t('setup.summary.language'), t(`setup.language.${locale}`)],
  ]

  function submit() {
    complete.mutate(body, {
      onSuccess: onDone,
      onError: (error) => closedMeanwhile(error) && onClosed(),
    })
  }

  return (
    <div className="flex flex-col gap-4 text-sm">
      <p>{t('setup.summary.text')}</p>
      <dl className="grid grid-cols-[max-content_1fr] gap-x-4 gap-y-1">
        {rows.map(([label, value, wrap = 'break-words']) => (
          <div key={label} className="contents">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className={`min-w-0 ${wrap}`}>{value}</dd>
          </div>
        ))}
      </dl>
      <SaveError error={complete.error} />
      <div className="flex justify-between gap-2">
        <Button type="button" variant="outline" onClick={onBack} disabled={complete.isPending}>
          {t('setup.back')}
        </Button>
        <Button type="button" onClick={submit} disabled={complete.isPending}>
          {complete.isPending ? t('setup.summary.submitting') : t('setup.summary.submit')}
        </Button>
      </div>
    </div>
  )
}

import { Link } from '@tanstack/react-router'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { useMe } from '@/features/auth/queries'
import { PageHeader } from '@/features/shared/states'
import { MyUsage } from '@/features/ai/usage/MyUsage'
import { DriveAccounts } from '@/features/drive/accounts/DriveAccounts'
import { TokensLink } from '@/features/tokens/TokensLink'
import { SUPPORTED_LOCALES, type Locale } from '@/lib/i18n'
import { LinkedAccounts } from './identities/LinkedAccounts'
import { PasswordForm } from './PasswordForm'
import { SessionsSection } from './sessions/SessionsSection'
import { TimeZoneSection } from './TimeZoneSection'
import { TotpSection } from './totp/TotpSection'
import { useChangeLocale } from './queries'
import { Mailboxes } from '@/features/mail/mailboxes/Mailboxes'

/** The person's own settings; `linked`/`linkError` come back from linking an account. */
export function ProfilePage({ linked, linkError }: { linked?: string; linkError?: string }) {
  const { t, i18n } = useTranslation()
  const changeLocale = useChangeLocale()
  const languageId = useId()
  const me = useMe()
  const mayRename = me?.permissions.includes('user.manage') ?? false
  return (
    <div className="max-w-xl">
      <PageHeader title={t('profile.title')} description={t('profile.description')} />
      {me && (
        <p className="mb-6 text-sm text-muted-foreground">
          {t('profile.nameWhere', { name: me.user.name })}{' '}
          {mayRename && (
            <Link
              to="/admin/users"
              className="font-medium text-primary underline-offset-4 hover:underline"
            >
              {t('profile.renameLink')}
            </Link>
          )}
        </p>
      )}
      <section className="flex flex-col gap-2">
        <Label htmlFor={languageId}>{t('profile.language')}</Label>
        <NativeSelect
          id={languageId}
          value={i18n.language}
          onChange={(event) => changeLocale(event.target.value as Locale)}
        >
          {SUPPORTED_LOCALES.map((locale) => (
            <option key={locale} value={locale}>
              {t(`userMenu.locales.${locale}`)}
            </option>
          ))}
        </NativeSelect>
      </section>
      <TimeZoneSection />
      <section className="mt-8 border-t pt-6">
        <PasswordForm />
      </section>
      <TotpSection />
      <SessionsSection />
      <LinkedAccounts linked={linked} linkError={linkError} />
      <DriveAccounts />
      <Mailboxes />
      <TokensLink />
      <MyUsage />
    </div>
  )
}

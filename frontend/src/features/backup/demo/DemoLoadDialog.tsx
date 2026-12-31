import { useId, useState, type ComponentProps } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { useMe } from '@/features/auth/queries'
import { SaveError } from '@/features/shared/forms'
import { FieldHelp } from '@/features/shared/help/FieldHelp'
import { ApiError } from '@/lib/api'
import { codeText } from '@/lib/errors'
import { SUPPORTED_LOCALES, type Locale } from '@/lib/i18n'
import { useLoadDemo, type Demo, type DemoLoadBody } from './queries'

/** The word typed where the installation is not fresh (`demo.CONFIRM`). */
export const CONFIRM_WORD = 'demo.example'

const PEOPLE = [
  ['Anna Nord', 'anna.nord@demo.example'],
  ['Ben Berg', 'ben.berg@demo.example'],
  ['Clara Klein', 'clara.klein@demo.example'],
  ['David Demir', 'david.demir@demo.example'],
  ['Eva Engel', 'eva.engel@demo.example'],
  ['Farid Faris', 'farid.faris@demo.example'],
] as const

/** The teams' spaces the demo makes, as each language names them (`app/demo`). */
const TEAMS: Record<Locale, { north: string; service: string }> = {
  de: { north: 'Team Nord', service: 'Kundenservice' },
  en: { north: 'Team North', service: 'Customer Service' },
}

type FocusEvent = Parameters<
  NonNullable<ComponentProps<typeof DialogContent>['onCloseAutoFocus']>
>[0]

/** Loading the demo data: what is made and what is not, the content's
 *  language and the people's password and, where the installation already holds content, the typed
 *  word and the backup made first. The password lives in this dialog's state alone. */
export function DemoLoadDialog({
  open,
  demo,
  onOpenChange,
  onLeft,
  onCloseAutoFocus,
}: {
  open: boolean
  demo: Demo
  onOpenChange: (open: boolean) => void
  /** The dialog closes because a load began or one was already running. */
  onLeft: () => void
  onCloseAutoFocus: (event: FocusEvent) => void
}) {
  const { t, i18n } = useTranslation()
  const me = useMe()
  const id = useId()
  /** Null: the person's own language, until another is chosen. */
  const [chosen, setChosen] = useState<Locale | null>(null)
  const language = chosen ?? ((me?.user.locale ?? i18n.language) === 'en' ? 'en' : 'de')
  const [password, setPassword] = useState('')
  const [typed, setTyped] = useState('')
  const load = useLoadDemo()
  const blocked = !demo.fresh && !demo.backup_possible
  const ready =
    password !== '' && (demo.fresh || typed === CONFIRM_WORD) && !blocked && !load.isPending

  const close = (next: boolean) => {
    if (!next) {
      setPassword('')
      setTyped('')
      setChosen(null)
      load.reset()
    }
    onOpenChange(next)
  }
  const leave = () => {
    onLeft()
    close(false)
  }
  const submit = () => {
    const body: DemoLoadBody = { people_password: password, language }
    if (!demo.fresh) body.confirm = typed
    load.mutate(body, {
      onSuccess: leave,
      onError: (error) => {
        if (error instanceof ApiError && error.code === 'demo.running') leave()
      },
    })
  }

  return (
    <Dialog open={open} onOpenChange={close}>
      <DialogContent
        onCloseAutoFocus={onCloseAutoFocus}
        className="flex max-h-[90dvh] flex-col sm:max-w-lg"
      >
        <DialogHeader>
          <DialogTitle>{t('backup.demo.dialog.title')}</DialogTitle>
          <DialogDescription>{t('backup.demo.dialog.text')}</DialogDescription>
        </DialogHeader>
        <form
          className="flex min-h-0 flex-col gap-4 text-sm"
          onSubmit={(event) => {
            event.preventDefault()
            if (ready) submit()
          }}
        >
          {/* The text scrolls, the buttons below stay in sight. */}
          <div className="-mx-4 flex min-h-0 flex-col gap-4 overflow-y-auto px-4 pb-1">
            <div>
              <p className="font-medium">{t('backup.demo.dialog.made')}</p>
              <ul className="ml-5 list-disc">
                <li>
                  {t('backup.demo.dialog.people')}
                  <ul className="ml-5 list-[circle]">
                    {PEOPLE.map(([name, email]) => (
                      <li key={email}>
                        {name}, <code className="text-xs">{email}</code>
                      </li>
                    ))}
                  </ul>
                </li>
                <li>{t('backup.demo.dialog.space', TEAMS[language])}</li>
                <li>{t('backup.demo.dialog.agents')}</li>
              </ul>
              <p className="mt-1">{t('backup.demo.dialog.notMade')}</p>
            </div>
            <p>{demo.fresh ? t('backup.demo.dialog.fresh') : t('backup.demo.dialog.notFresh')}</p>
            {demo.backup_possible ? (
              <p>{t('backup.demo.dialog.backupFirst')}</p>
            ) : demo.fresh ? (
              <p className="font-medium">{t('backup.demo.dialog.noWayBack')}</p>
            ) : (
              <Alert variant="destructive">
                <AlertDescription>{t('backup.demo.dialog.backupMissing')}</AlertDescription>
              </Alert>
            )}
            <div className="flex flex-col gap-1.5">
              <Label htmlFor={`${id}-language`}>{t('backup.demo.dialog.language')}</Label>
              <NativeSelect
                id={`${id}-language`}
                aria-describedby={`${id}-language-help`}
                value={language}
                onChange={(event) => setChosen(event.target.value as Locale)}
              >
                {SUPPORTED_LOCALES.map((locale) => (
                  <option key={locale} value={locale}>
                    {t(`userMenu.locales.${locale}`)}
                  </option>
                ))}
              </NativeSelect>
              <FieldHelp id={`${id}-language-help`}>
                {t('backup.demo.dialog.languageHelp')}
              </FieldHelp>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor={`${id}-password`}>{t('backup.demo.dialog.password')}</Label>
              <Input
                id={`${id}-password`}
                type="password"
                autoComplete="new-password"
                aria-describedby={`${id}-password-help`}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
              <FieldHelp id={`${id}-password-help`}>
                {t('backup.demo.dialog.passwordHelp')}
              </FieldHelp>
            </div>
            {!demo.fresh && (
              <div className="flex flex-col gap-1.5">
                <Label htmlFor={`${id}-confirm`}>
                  {t('backup.demo.dialog.confirm', { word: CONFIRM_WORD })}
                </Label>
                <Input
                  id={`${id}-confirm`}
                  autoComplete="off"
                  spellCheck={false}
                  aria-describedby={`${id}-confirm-help`}
                  value={typed}
                  onChange={(event) => setTyped(event.target.value)}
                />
                <FieldHelp id={`${id}-confirm-help`}>
                  {t('backup.demo.dialog.confirmHelp')}
                </FieldHelp>
              </div>
            )}
            <LoadError error={load.error} />
          </div>
          <DialogFooter className="shrink-0">
            <Button type="button" variant="outline" onClick={() => close(false)}>
              {t('actions.cancel')}
            </Button>
            <Button type="submit" disabled={!ready}>
              {load.isPending ? t('backup.demo.dialog.starting') : t('backup.demo.dialog.submit')}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

/** A refused load; a refused password says the rule it broke (`details.reason`). */
function LoadError({ error }: { error: unknown }) {
  const { t } = useTranslation()
  if (!error) return null
  const reason =
    error instanceof ApiError && error.code === 'demo.password_invalid'
      ? error.details?.reason
      : undefined
  const ruled = typeof reason === 'string' && /^[a-z_.]+$/.test(reason) ? codeText(t, reason) : ''
  if (!ruled) return <SaveError error={error} />
  return (
    <Alert variant="destructive">
      <AlertDescription>{ruled}</AlertDescription>
    </Alert>
  )
}

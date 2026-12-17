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
import { SaveError } from '@/features/shared/forms'
import { FieldHelp } from '@/features/shared/help/FieldHelp'
import { ApiError } from '@/lib/api'
import { codeText } from '@/lib/errors'
import { useLoadDemo, type Demo, type DemoLoadBody } from './queries'

/** The word typed where the installation is not fresh (`demo.CONFIRM`). */
export const CONFIRM_WORD = 'demo.example'

const PEOPLE = [
  ['Anna Nord', 'anna.nord@demo.example'],
  ['Ben Berg', 'ben.berg@demo.example'],
  ['Clara Klein', 'clara.klein@demo.example'],
] as const

type FocusEvent = Parameters<
  NonNullable<ComponentProps<typeof DialogContent>['onCloseAutoFocus']>
>[0]

/** Loading the demo data: what is made and what is not, what counts as fresh, the
 *  people's password and, where the installation already holds content, the typed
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
  const { t } = useTranslation()
  const id = useId()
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
      load.reset()
    }
    onOpenChange(next)
  }
  const leave = () => {
    onLeft()
    close(false)
  }
  const submit = () => {
    const body: DemoLoadBody = demo.fresh
      ? { people_password: password }
      : { people_password: password, confirm: typed }
    load.mutate(body, {
      onSuccess: leave,
      onError: (error) => {
        if (error instanceof ApiError && error.code === 'demo.running') leave()
      },
    })
  }

  return (
    <Dialog open={open} onOpenChange={close}>
      <DialogContent onCloseAutoFocus={onCloseAutoFocus} className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{t('backup.demo.dialog.title')}</DialogTitle>
          <DialogDescription>{t('backup.demo.dialog.text')}</DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4 text-sm"
          onSubmit={(event) => {
            event.preventDefault()
            if (ready) submit()
          }}
        >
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
              <li>{t('backup.demo.dialog.space')}</li>
              <li>{t('backup.demo.dialog.agents')}</li>
            </ul>
            <p className="mt-1">{t('backup.demo.dialog.notMade')}</p>
          </div>
          <p>{demo.fresh ? t('backup.demo.dialog.fresh') : t('backup.demo.dialog.notFresh')}</p>
          {demo.fresh && !demo.backup_possible && (
            <p className="font-medium">{t('backup.demo.dialog.noWayBack')}</p>
          )}
          {!demo.fresh &&
            (demo.backup_possible ? (
              <p>{t('backup.demo.dialog.backupFirst')}</p>
            ) : (
              <Alert variant="destructive">
                <AlertDescription>{t('backup.demo.dialog.backupMissing')}</AlertDescription>
              </Alert>
            ))}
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
            <FieldHelp id={`${id}-password-help`}>{t('backup.demo.dialog.passwordHelp')}</FieldHelp>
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
              <FieldHelp id={`${id}-confirm-help`}>{t('backup.demo.dialog.confirmHelp')}</FieldHelp>
            </div>
          )}
          <LoadError error={load.error} />
          <DialogFooter>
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

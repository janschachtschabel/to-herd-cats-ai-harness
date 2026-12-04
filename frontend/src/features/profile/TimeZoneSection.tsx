import { X } from 'lucide-react'
import { useId, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertAction, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { useMe } from '@/features/auth/queries'
import { timeZones } from '@/features/automations/zoned'
import { errorMessage } from '@/lib/errors'
import { useChangeTimeZone } from './queries'

/** The person's own time zone (none until set): the calendar's working hours and her
 *  all-day busy times are read in it. A zone the browser does not list stays shown. */
export function TimeZoneSection() {
  const { t } = useTranslation()
  const me = useMe()
  const change = useChangeTimeZone()
  const id = useId()
  const hintId = useId()
  const zones = useMemo(() => timeZones(), [])
  if (!me) return null
  const stored = me.user.time_zone ?? ''
  const value = change.isPending ? (change.variables.timeZone ?? '') : stored
  return (
    <section className="mt-6 flex flex-col gap-2">
      <Label htmlFor={id}>{t('profile.timeZone.label')}</Label>
      <NativeSelect
        id={id}
        aria-describedby={hintId}
        value={value}
        onChange={(event) =>
          change.mutate({ timeZone: event.target.value || null, version: me.user.version })
        }
      >
        <option value="">{t('profile.timeZone.none')}</option>
        {value && !zones.includes(value) && <option value={value}>{value}</option>}
        {zones.map((zone) => (
          <option key={zone} value={zone}>
            {zone}
          </option>
        ))}
      </NativeSelect>
      <p id={hintId} className="text-muted-foreground text-sm">
        {t('profile.timeZone.hint')}
      </p>
      {change.isError && (
        <Alert variant="destructive">
          <AlertTitle>{t('profile.timeZone.notSaved')}</AlertTitle>
          <AlertDescription>{errorMessage(t, change.error)}</AlertDescription>
          <AlertAction>
            <Button
              variant="ghost"
              size="icon"
              aria-label={t('actions.close')}
              onClick={() => change.reset()}
            >
              <X aria-hidden />
            </Button>
          </AlertAction>
        </Alert>
      )}
    </section>
  )
}

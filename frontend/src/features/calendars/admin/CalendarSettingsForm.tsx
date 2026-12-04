import { useQueryClient } from '@tanstack/react-query'
import { useId, useState, type FormEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import {
  calendarSettingsQuery,
  settingsBody,
  shownSwitches,
  useSaveCalendarSettings,
  type CalendarSettings,
  type Switches,
} from './queries'

/** The two switches, both off by default because data leaves the house: people
 *  connecting their own external calendars (`calendar.sync`) and feeds for other
 *  calendar apps (`calendar.feed`). Only the switches the person touched are sent (a
 *  difference from the row as she opened it), at the version read; after a 409 the
 *  current version is loaded, her switches kept and the others shown as stored now.
 *  Switching feeds off ends every feed (no token comes back with the switch), so it is
 *  asked first, and only when she switched them off herself. */
export function CalendarSettingsForm({ settings }: { settings: CalendarSettings }) {
  const { t } = useTranslation()
  const id = useId()
  const queryClient = useQueryClient()
  const save = useSaveCalendarSettings()
  const [opened, setOpened] = useState<Switches>(settings)
  const [touched, setTouched] = useState<Partial<Switches>>({})
  const [confirming, setConfirming] = useState(false)
  const shown = shownSwitches(settings, touched)
  const body = settingsBody(opened, touched, settings.version)
  const changed = Object.keys(body).length > 1
  const send = () =>
    save.mutate(body, {
      onSuccess: (saved) => {
        setConfirming(false)
        setOpened(saved)
        setTouched({})
      },
    })
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (body.feeds_enabled === false) {
      save.reset()
      setConfirming(true)
    } else send()
  }
  const reload = async () => {
    setConfirming(false)
    await queryClient.fetchQuery({ ...calendarSettingsQuery, staleTime: 0 })
    save.reset()
  }
  // A switch set back to how it was opened is untouched again: it follows the row.
  const toggle = (name: keyof Switches) => (on: boolean) =>
    setTouched((was) => {
      const { [name]: _dropped, ...rest } = was
      return on === opened[name] ? rest : { ...rest, [name]: on }
    })

  return (
    <form
      onSubmit={submit}
      aria-labelledby={`${id}-title`}
      className="flex max-w-2xl flex-col gap-4 rounded-lg border p-4"
    >
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('calendar.admin.title')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('calendar.admin.hint')}</p>
      </div>
      <Switch checked={shown.sync_enabled} onChange={toggle('sync_enabled')}>
        <span className="font-medium">{t('calendar.admin.sync')}</span>
        <span className="block text-xs text-muted-foreground">{t('calendar.admin.syncHint')}</span>
      </Switch>
      <Switch checked={shown.feeds_enabled} onChange={toggle('feeds_enabled')}>
        <span className="font-medium">{t('calendar.admin.feeds')}</span>
        <span className="block text-xs text-muted-foreground">{t('calendar.admin.feedsHint')}</span>
      </Switch>
      {!confirming && <SaveError error={save.error} onReload={() => void reload()} />}
      <div>
        <Button type="submit" size="sm" disabled={save.isPending || !changed}>
          {t('actions.save')}
        </Button>
      </div>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title={t('calendar.admin.feedsOffTitle')}
        text={t('calendar.admin.feedsOffText')}
        confirmLabel={t('calendar.admin.feedsOff')}
        destructive
        pending={save.isPending}
        error={save.error}
        errorView={
          save.error ? <SaveError error={save.error} onReload={() => void reload()} /> : undefined
        }
        onConfirm={send}
      />
    </form>
  )
}

function Switch({
  checked,
  onChange,
  children,
}: {
  checked: boolean
  onChange: (on: boolean) => void
  children: ReactNode
}) {
  return (
    <label className="flex items-start gap-2 text-sm">
      <input
        type="checkbox"
        className="mt-0.5 size-4 accent-primary"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span>{children}</span>
    </label>
  )
}

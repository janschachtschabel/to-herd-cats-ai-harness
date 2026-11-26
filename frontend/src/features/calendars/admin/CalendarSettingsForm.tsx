import { useQueryClient } from '@tanstack/react-query'
import { useId, useState, type FormEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import {
  calendarSettingsQuery,
  settingsBody,
  useSaveCalendarSettings,
  type CalendarSettings,
  type Switches,
} from './queries'

/** The two switches, both off by default because data leaves the house: people
 *  connecting their own external calendars (`calendar.sync`) and feeds for other
 *  calendar apps (`calendar.feed`). Only what changed is sent, at the version read;
 *  after a 409 the current version is loaded and the choice kept. Switching feeds off
 *  ends every feed (no token comes back with the switch), so it is asked first. */
export function CalendarSettingsForm({ settings }: { settings: CalendarSettings }) {
  const { t } = useTranslation()
  const id = useId()
  const queryClient = useQueryClient()
  const save = useSaveCalendarSettings()
  const [chosen, setChosen] = useState<Switches>({
    sync_enabled: settings.sync_enabled,
    feeds_enabled: settings.feeds_enabled,
  })
  const [confirming, setConfirming] = useState(false)
  const body = settingsBody(settings, chosen, settings.version)
  const changed = Object.keys(body).length > 1
  const send = () => save.mutate(body, { onSuccess: () => setConfirming(false) })
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (body.feeds_enabled === false) setConfirming(true)
    else send()
  }
  const reload = async () => {
    await queryClient.fetchQuery({ ...calendarSettingsQuery, staleTime: 0 })
    save.reset()
  }
  const toggle = (name: keyof Switches) => (on: boolean) =>
    setChosen((was) => ({ ...was, [name]: on }))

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
      <Switch checked={chosen.sync_enabled} onChange={toggle('sync_enabled')}>
        <span className="font-medium">{t('calendar.admin.sync')}</span>
        <span className="block text-xs text-muted-foreground">{t('calendar.admin.syncHint')}</span>
      </Switch>
      <Switch checked={chosen.feeds_enabled} onChange={toggle('feeds_enabled')}>
        <span className="font-medium">{t('calendar.admin.feeds')}</span>
        <span className="block text-xs text-muted-foreground">{t('calendar.admin.feedsHint')}</span>
      </Switch>
      <SaveError error={save.error} onReload={() => void reload()} />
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
        error={null}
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

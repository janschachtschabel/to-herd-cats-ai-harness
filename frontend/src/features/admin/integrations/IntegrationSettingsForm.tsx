import { useQueryClient } from '@tanstack/react-query'
import { useId, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import {
  integrationSettingsQuery,
  settingsBody,
  shownSwitches,
  useSaveIntegrationSettings,
  type IntegrationSettings,
  type Switches,
} from './queries'

/** The switches, all off by default because files, mail and notes of others reach the
 *  system: Google Drive (`drive.manage`), mailboxes (`mail.manage`) and Obsidian vaults
 *  (`obsidian.manage`); a switch whose
 *  right she lacks is shown, not changeable. Only the switches she touched are sent, at
 *  the version read; after a 409 the current version is loaded and her switches kept.
 *  Off, connections rest (they come back with the switch) and links keep their titles;
 *  the keys of connected vaults end for good. */
export function IntegrationSettingsForm({
  settings,
  mayDrive,
  mayMail,
  mayObsidian,
}: {
  settings: IntegrationSettings
  mayDrive: boolean
  mayMail: boolean
  mayObsidian: boolean
}) {
  const { t } = useTranslation()
  const id = useId()
  const queryClient = useQueryClient()
  const save = useSaveIntegrationSettings()
  const [touched, setTouched] = useState<Partial<Switches>>({})
  const shown = shownSwitches(settings, touched)
  const body = settingsBody(settings, touched, settings.version)
  const changed = Object.keys(body).length > 1
  const submit = (event: FormEvent) => {
    event.preventDefault()
    save.mutate(body, {
      onSuccess: () => {
        setTouched({})
      },
    })
  }
  const reload = async () => {
    await queryClient.fetchQuery({ ...integrationSettingsQuery, staleTime: 0 })
    save.reset()
  }
  const toggle = (name: keyof Switches) => (on: boolean) =>
    setTouched((was) => {
      const { [name]: _dropped, ...rest } = was
      return on === settings[name] ? rest : { ...rest, [name]: on }
    })
  return (
    <form
      onSubmit={submit}
      aria-labelledby={`${id}-title`}
      className="flex flex-col gap-4 rounded-lg border p-4"
    >
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('drive.admin.switchesTitle')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('drive.admin.switchesHint')}</p>
      </div>
      <HelpSwitch
        checked={shown.drive_enabled}
        disabled={!mayDrive}
        onChange={toggle('drive_enabled')}
        label={t('drive.admin.drive')}
        help={t('drive.admin.driveHint')}
      />
      <HelpSwitch
        checked={shown.mail_enabled}
        disabled={!mayMail}
        onChange={toggle('mail_enabled')}
        label={t('drive.admin.mail')}
        help={t('drive.admin.mailHint')}
      />
      <HelpSwitch
        checked={shown.obsidian_enabled}
        disabled={!mayObsidian}
        onChange={toggle('obsidian_enabled')}
        label={t('drive.admin.obsidian')}
        help={t('drive.admin.obsidianHint')}
      />
      <SaveError error={save.error} onReload={() => void reload()} />
      <div>
        <Button type="submit" size="sm" disabled={save.isPending || !changed}>
          {t('actions.save')}
        </Button>
      </div>
    </form>
  )
}

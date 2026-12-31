import { useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { isConflict, SaveError } from '@/features/shared/forms'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import {
  boardSettingsQuery,
  useBoardSettings,
  useSaveBoardSettings,
  type BoardSettings,
} from './queries'

/** The administration's page for whiteboards (`board.manage`): one switch, on unless
 *  somebody turned it off. */
export function BoardSettingsPage() {
  const { t } = useTranslation()
  const settings = useBoardSettings()
  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={t('boards.title')} description={t('boards.admin.description')} />
      {settings.isPending ? (
        <LoadingState rows={2} />
      ) : settings.isError ? (
        <ErrorState error={settings.error} onRetry={() => void settings.refetch()} />
      ) : (
        <SwitchForm settings={settings.data} />
      )}
    </div>
  )
}

/** Switching off is asked about: it takes the boards from everyone's sight. */
function SwitchForm({ settings }: { settings: BoardSettings }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const save = useSaveBoardSettings()
  const [touched, setTouched] = useState<boolean | null>(null)
  const [asking, setAsking] = useState(false)
  const enabled = touched ?? settings.enabled
  const send = () =>
    save.mutate(
      { enabled, version: settings.version },
      {
        onSuccess: () => {
          setTouched(null)
          setAsking(false)
        },
        // A conflict is told in the form, where the current state can be loaded.
        onError: (error) => isConflict(error) && setAsking(false),
      },
    )
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (enabled) send()
    else setAsking(true)
  }
  const reload = async () => {
    await queryClient.fetchQuery({ ...boardSettingsQuery, staleTime: 0 })
    save.reset()
  }
  return (
    <form
      onSubmit={submit}
      aria-label={t('boards.title')}
      className="flex max-w-3xl flex-col gap-4 rounded-lg border p-4"
    >
      <HelpSwitch
        checked={enabled}
        onChange={(on) => setTouched(on === settings.enabled ? null : on)}
        label={t('boards.admin.enabled')}
        help={t('boards.admin.enabledHelp')}
      />
      <p>
        <HelpLink doc="whiteboards">{t('boards.admin.docs')}</HelpLink>
      </p>
      {!asking && <SaveError error={save.error} onReload={() => void reload()} />}
      <div>
        <Button type="submit" size="sm" disabled={save.isPending || enabled === settings.enabled}>
          {t('actions.save')}
        </Button>
      </div>
      <ConfirmDialog
        open={asking}
        title={t('boards.admin.offTitle')}
        text={t('boards.admin.offText')}
        confirmLabel={t('boards.admin.off')}
        pending={save.isPending}
        error={save.error}
        onConfirm={send}
        onOpenChange={setAsking}
      />
    </form>
  )
}

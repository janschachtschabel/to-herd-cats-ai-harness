import { useId, useState, type FormEvent } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { SaveError } from '@/features/shared/forms'
import { HelpSwitch } from '@/features/shared/help/HelpSwitch'
import type { Schemas } from '@/lib/api'
import { mcpSettingsQuery, useSaveMcpSettings, type McpSettings } from './queries'

const LOCATIONS: readonly Schemas['DataLocation'][] = ['external', 'eu', 'local']

/** The organisation's MCP switch (who holds `mcp.use`), the switch for giving AI members
 *  work through tokens and what an MCP client counts as for the spaces' AI policy. Saves at the version read; after a 409 the fresh version
 *  is loaded and the choice made is kept. */
export function McpSettingsForm({ settings }: { settings: McpSettings }) {
  const { t } = useTranslation()
  const id = useId()
  const queryClient = useQueryClient()
  const save = useSaveMcpSettings()
  // Only what she touched differs from the stored row; it is saved at the version it was
  // touched at, so another admin's change meanwhile is a conflict (AU5-6).
  const [touched, setTouched] = useState<Partial<McpSettings>>({})
  const [base, setBase] = useState(settings.version)
  const { enabled, data_location: location, agents_enabled: agents } = { ...settings, ...touched }
  const changed =
    enabled !== settings.enabled ||
    location !== settings.data_location ||
    agents !== settings.agents_enabled

  const touch = (change: Partial<McpSettings>) => {
    if (!changed) setBase(settings.version)
    setTouched((was) => ({ ...was, ...change }))
  }
  const submit = (event: FormEvent) => {
    event.preventDefault()
    save.mutate(
      { enabled, data_location: location, agents_enabled: agents, version: base },
      { onSuccess: () => setTouched({}) },
    )
  }
  const reload = async () => {
    const fresh = await queryClient.fetchQuery({ ...mcpSettingsQuery, staleTime: 0 })
    setBase(fresh.version)
    save.reset()
  }

  return (
    <form
      onSubmit={submit}
      aria-labelledby={`${id}-title`}
      className="flex flex-col gap-4 rounded-lg border p-4"
    >
      <div>
        <h2 id={`${id}-title`} className="text-base font-semibold">
          {t('tokens.admin.settings.title')}
        </h2>
        <p className="text-sm text-muted-foreground">{t('tokens.admin.settings.hint')}</p>
      </div>
      <HelpSwitch
        checked={enabled}
        onChange={(on) => touch({ enabled: on })}
        label={t('tokens.admin.settings.enabled')}
        help={t('tokens.admin.settings.enabledHint')}
      />
      <p role="status" className="text-xs text-muted-foreground">
        {settings.enabled ? t('tokens.admin.settings.on') : t('tokens.admin.settings.off')}
      </p>
      <HelpSwitch
        checked={agents}
        onChange={(on) => touch({ agents_enabled: on })}
        label={t('tokens.admin.settings.agents')}
        help={t('tokens.admin.settings.agentsHint')}
      />
      <div className="flex flex-col gap-1.5">
        <label htmlFor={`${id}-location`} className="text-sm font-medium">
          {t('tokens.admin.settings.location')}
        </label>
        <div className="max-w-xs">
          <NativeSelect
            id={`${id}-location`}
            aria-describedby={`${id}-location-hint`}
            value={location}
            onChange={(event) =>
              touch({ data_location: event.target.value as Schemas['DataLocation'] })
            }
          >
            {LOCATIONS.map((value) => (
              <option key={value} value={value}>
                {t(`ai.locations.${value}`)}
              </option>
            ))}
          </NativeSelect>
        </div>
        <p id={`${id}-location-hint`} className="text-xs text-muted-foreground">
          {t('tokens.admin.settings.locationHint')}
        </p>
      </div>
      <SaveError error={save.error} onReload={() => void reload()} />
      <div>
        <Button type="submit" size="sm" disabled={save.isPending || !changed}>
          {t('actions.save')}
        </Button>
      </div>
    </form>
  )
}

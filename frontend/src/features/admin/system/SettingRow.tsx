import { useTranslation } from 'react-i18next'
import { shownValue } from './format'
import type { SystemSetting } from './queries'

/** One setting: its name in words with the explanation and the variable as code (below
 *  them, so it has the width to be read on a phone; AU9-6), and the
 *  value (a secret only as set or not set). */
export function SettingRow({ setting }: { setting: SystemSetting }) {
  const { t } = useTranslation()
  const key = `system.settings.${setting.name}`
  return (
    <tr className="border-b align-top last:border-0">
      <th scope="row" className="py-2 pr-4 text-left font-normal">
        <span className="font-medium">{t(`${key}.label`)}</span>
        <p className="text-xs text-muted-foreground">{t(`${key}.help`)}</p>
        <code className="text-xs break-all">{setting.name}</code>
      </th>
      <td className="w-1/3 py-2">
        <span className="[overflow-wrap:anywhere]">{shownValue(t, setting)}</span>
        {setting.default && setting.shown !== 'unset' && setting.shown !== 'elsewhere' && (
          <span className="ml-2 text-xs text-muted-foreground">({t('system.default')})</span>
        )}
      </td>
    </tr>
  )
}

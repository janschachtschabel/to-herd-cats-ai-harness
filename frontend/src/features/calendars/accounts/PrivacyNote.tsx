import { ShieldAlert } from 'lucide-react'
import { useTranslation } from 'react-i18next'

/** What linking means for who may see it (plan M10, J1): the mirrored events lie in
 *  one's personal space, which an admin can open (audited); „only availability“ keeps
 *  no content here. Said where one connects and where one picks calendars. */
export function PrivacyNote() {
  const { t } = useTranslation()
  return (
    <div role="note" className="flex gap-2 rounded-lg border bg-muted/40 p-3 text-sm">
      <ShieldAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
      <p>{t('calendar.accounts.privacy')}</p>
    </div>
  )
}

import { Eye } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { Conversation } from '@/lib/api'
import { formatDateTime } from '@/lib/format'

/** Every time an administrator looked into a direct message or a chat (spec 5.5). */
export function InspectionNotes({ conversation }: { conversation: Conversation }) {
  const { t, i18n } = useTranslation()
  if ((conversation.inspections ?? []).length === 0) return null
  return (
    <ul className="mt-2 flex flex-col gap-1" aria-label={t('messaging.dm.inspectionsLabel')}>
      {(conversation.inspections ?? []).map((note) => (
        <li
          key={note.at}
          className="flex items-center gap-2 rounded-md bg-amber-50 px-2 py-1 text-xs text-amber-900 dark:bg-amber-500/10 dark:text-amber-200"
        >
          <Eye className="size-3.5 shrink-0" aria-hidden />
          {t('messaging.dm.inspected', {
            when: formatDateTime(note.at, i18n.language),
            admin: note.admin_name,
          })}
        </li>
      ))}
    </ul>
  )
}

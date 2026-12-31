import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import type { LibraryEntry, LibraryLanguage } from './queries'

/** What the target holds of an entry; an adopted skill names its language only where it
 *  is not the one chosen in the dialog. */
export function StateBadge({
  entry,
  language,
}: {
  entry: LibraryEntry
  language: LibraryLanguage
}) {
  const { t } = useTranslation()
  if (entry.state === 'available') return null
  const other = entry.skill_language !== null && entry.skill_language !== language
  return (
    <Badge variant="outline">
      {other
        ? t(`skills.library.adoptedIn.${entry.skill_language}`)
        : t(`skills.library.state.${entry.state}`)}
    </Badge>
  )
}

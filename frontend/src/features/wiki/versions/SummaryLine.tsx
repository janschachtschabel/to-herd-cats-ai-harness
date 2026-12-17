import { useTranslation } from 'react-i18next'

import { summaryOf } from './summary'

/** A version's summary under its number: the writer's words, or which version a restore brought back. */
export function SummaryLine({ source, summary }: { source: string; summary: string | null }) {
  const { t } = useTranslation()
  const shown = summaryOf(source, summary)
  if (!shown) return null
  return (
    <p className="text-muted-foreground">
      {'restored' in shown
        ? t('wiki.versions.restoredFrom', { number: shown.restored })
        : shown.text}
    </p>
  )
}

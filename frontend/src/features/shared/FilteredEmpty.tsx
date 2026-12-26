import { SearchX } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { pageStart, usePageFocus } from './focus'
import { EmptyState } from './states'

/** A list that is empty only because of what one searched or chose, with the way back to
 *  all of it. The button goes with the reset, so the page's heading takes the focus. */
export function FilteredEmpty({ text, onReset }: { text: string; onReset: () => void }) {
  const { t } = useTranslation()
  const page = usePageFocus()
  return (
    <EmptyState text={text} icon={SearchX}>
      <Button
        size="sm"
        variant="outline"
        onClick={() => {
          onReset()
          pageStart(page?.current)?.focus({ preventScroll: true })
        }}
      >
        {t('states.resetFilters')}
      </Button>
    </EmptyState>
  )
}

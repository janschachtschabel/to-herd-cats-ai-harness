import { Check, X } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useBoardContext } from './context'

/** Takes what an AI member suggested, or takes it away. */
export function SuggestionButtons({ ids }: { ids: string[] }) {
  const { t } = useTranslation()
  const { accept, remove } = useBoardContext()
  return (
    <span className="nodrag flex gap-1">
      <Button size="sm" variant="outline" onClick={() => accept(ids)}>
        <Check aria-hidden />
        {t('boards.canvas.accept')}
      </Button>
      <Button size="sm" variant="outline" onClick={() => remove(ids)}>
        <X aria-hidden />
        {t('boards.canvas.decline')}
      </Button>
    </span>
  )
}

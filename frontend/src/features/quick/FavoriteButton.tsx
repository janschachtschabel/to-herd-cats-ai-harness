import { Star } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { cn } from '@/lib/utils'
import { useFavorites, useKeepFavorite } from './queries'
import type { Opened } from './recent'

/** Keeps a page or ticket in one's own list, or lets it go. Nobody else sees it. */
export function FavoriteButton({
  kind,
  id,
  size = 'icon',
}: Opened & { size?: 'icon' | 'icon-sm' }) {
  const { t } = useTranslation()
  const favorites = useFavorites()
  const keep = useKeepFavorite({ kind, id })
  const kept = favorites.data?.some((one) => one.id === id) ?? false
  return (
    <Button
      variant="ghost"
      size={size}
      aria-label={t('quick.favorite')}
      aria-pressed={kept}
      aria-disabled={!favorites.data || keep.isPending || undefined}
      onClick={() => {
        if (!favorites.data || keep.isPending) return
        keep.mutate(!kept, {
          onError: (error) =>
            notify({ id: 'favorite', text: errorMessage(t, error), tone: 'error' }),
        })
      }}
    >
      <Star aria-hidden className={cn(kept && 'fill-current text-primary')} />
    </Button>
  )
}

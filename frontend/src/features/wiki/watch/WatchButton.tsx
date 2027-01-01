import { Eye } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { cn } from '@/lib/utils'
import { usePageWatch, useSetPageWatch, type Watched } from './queries'

const CHOICES: Watched[] = ['off', 'page', 'branch']

/** Asks to be told in „Aktivität“ when the page changes, alone or with all below it.
 *  Nobody else sees it. */
export function WatchButton({ pageId }: { pageId: string }) {
  const { t } = useTranslation()
  const watch = usePageWatch(pageId)
  const set = useSetPageWatch(pageId)
  if (!watch.data) return null
  const { watching, with_children, above } = watch.data
  const now: Watched = !watching ? 'off' : with_children ? 'branch' : 'page'
  const told = watching || above !== null
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={t(told ? 'wiki.watch.on' : 'wiki.watch.off')}
        >
          <Eye aria-hidden className={cn(told && 'text-primary', watching && 'fill-primary/25')} />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>{t('wiki.watch.title')}</DropdownMenuLabel>
        <DropdownMenuRadioGroup
          value={now}
          onValueChange={(value) =>
            set.mutate(value as Watched, {
              onError: (error) =>
                notify({ id: 'watch', text: errorMessage(t, error), tone: 'error' }),
            })
          }
        >
          {CHOICES.map((choice) => (
            <DropdownMenuRadioItem key={choice} value={choice} disabled={set.isPending}>
              {t(`wiki.watch.choice.${choice}`)}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
        {above && (
          <p className="max-w-64 px-2 py-1.5 text-xs text-muted-foreground">
            {t('wiki.watch.above', { title: above.title })}
          </p>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

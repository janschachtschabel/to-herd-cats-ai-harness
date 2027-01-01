import { Link } from '@tanstack/react-router'
import { Star } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { errorMessage } from '@/lib/errors'
import { type QuickTarget, useFavorites, useRecent } from './queries'
import { TargetRow } from './TargetRow'

/** How many of what was opened last the menu shows. */
const SHOWN = 8

function Group({
  label,
  empty,
  items,
  isPending,
  error,
}: {
  label: string
  empty: string
  items: QuickTarget[]
  isPending: boolean
  error: Error | null
}) {
  const { t } = useTranslation()
  const note = error ? errorMessage(t, error) : isPending ? t('states.loading') : empty
  return (
    <DropdownMenuGroup aria-label={label}>
      <DropdownMenuLabel className="text-xs text-muted-foreground">{label}</DropdownMenuLabel>
      {items.length === 0 && <p className="px-2 pb-2 text-sm text-muted-foreground">{note}</p>}
      {items.map((target) => (
        <DropdownMenuItem key={target.id} asChild>
          {target.number === null ? (
            <Link to="/go/page/$pageId" params={{ pageId: target.id }} search={{ file: true }}>
              <TargetRow target={target} />
            </Link>
          ) : (
            <Link to="/tickets/$number" params={{ number: String(target.number) }}>
              <TargetRow target={target} />
            </Link>
          )}
        </DropdownMenuItem>
      ))}
    </DropdownMenuGroup>
  )
}

function Lists() {
  const { t } = useTranslation()
  const favorites = useFavorites({ fresh: true })
  const recent = useRecent()
  return (
    <>
      <Group
        label={t('quick.favorites')}
        empty={t('quick.noFavorites')}
        items={favorites.data ?? []}
        isPending={favorites.isPending}
        error={favorites.data ? null : favorites.error}
      />
      <DropdownMenuSeparator />
      <Group
        label={t('quick.recent')}
        empty={t('quick.noRecent')}
        items={recent.items.slice(0, SHOWN)}
        isPending={recent.isPending}
        error={recent.error}
      />
    </>
  )
}

/** What one keeps and what one opened last, from every page. */
export function QuickMenu() {
  const { t } = useTranslation()
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={t('quick.menu')}>
          <Star aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent className="w-88">
        <Lists />
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

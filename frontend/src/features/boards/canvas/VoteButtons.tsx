import { SmilePlus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useBoardContext } from './context'
import type { Item } from './items'
import { FIRST, isMine, MORE } from './votes'

/** One's own vote for a thing, for readers too. */
export function VoteButtons({ item }: { item: Item }) {
  const { t } = useTranslation()
  const { vote } = useBoardContext()
  return (
    <>
      {FIRST.map(([symbol, sign]) => (
        <Button
          key={symbol}
          type="button"
          size="icon-sm"
          variant={isMine(item, symbol) ? 'secondary' : 'ghost'}
          aria-pressed={isMine(item, symbol)}
          className="aria-pressed:ring-2 aria-pressed:ring-primary"
          aria-label={t(`boards.canvas.votes.${symbol}`)}
          onClick={() => vote(item, symbol)}
        >
          <span aria-hidden className="text-base">
            {sign}
          </span>
        </Button>
      ))}
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            type="button"
            size="icon-sm"
            variant="ghost"
            aria-label={t('boards.canvas.votes.more')}
          >
            <SmilePlus aria-hidden />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          {MORE.map(([symbol, sign]) => (
            <DropdownMenuCheckboxItem
              key={symbol}
              checked={isMine(item, symbol)}
              onCheckedChange={() => vote(item, symbol)}
            >
              <span aria-hidden>{sign}</span>
              {t(`boards.canvas.votes.${symbol}`)}
            </DropdownMenuCheckboxItem>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>
    </>
  )
}

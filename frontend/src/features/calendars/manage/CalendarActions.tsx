import { Plus, Rss, Settings2 } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { SpaceChoice } from './CalendarFields'
import { SubscribeDialog } from '../subscriptions/SubscribeDialog'
import { CreateCalendarDialog } from './CreateCalendarDialog'

/** The page's own actions beside „Neuer Termin“: a new calendar or a subscription in
 *  a space one moderates (`spaces`). Nothing is shown when nothing is offered. */
export function CalendarActions({ spaces, zone }: { spaces: SpaceChoice[]; zone: string }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'create' | 'subscribe' | null>(null)
  const show = (which: typeof open) => (next: boolean) => setOpen(next ? which : null)
  if (spaces.length === 0) return null
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button type="button" variant="outline">
            <Settings2 aria-hidden />
            {t('calendar.manage.menu')}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem onSelect={() => setOpen('create')}>
            <Plus aria-hidden />
            {t('calendar.manage.create')}
          </DropdownMenuItem>
          <DropdownMenuItem onSelect={() => setOpen('subscribe')}>
            <Rss aria-hidden />
            {t('calendar.subscriptions.create')}
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <CreateCalendarDialog
        open={open === 'create'}
        spaces={spaces}
        zone={zone}
        onOpenChange={show('create')}
      />
      <SubscribeDialog
        open={open === 'subscribe'}
        spaces={spaces}
        zone={zone}
        onOpenChange={show('subscribe')}
      />
    </>
  )
}

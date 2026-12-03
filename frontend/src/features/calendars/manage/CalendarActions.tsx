import { Link } from '@tanstack/react-router'
import { CalendarSync, Plus, Rss, Settings2, Share2 } from 'lucide-react'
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
import { usePermission } from '@/features/auth/queries'
import { useHasAccounts } from '../accounts/queries'
import { FeedsDialog } from '../feeds/FeedsDialog'
import { SubscribeDialog } from '../subscriptions/SubscribeDialog'
import { CreateCalendarDialog } from './CreateCalendarDialog'

/** The page's own actions beside „Neuer Termin“: a new calendar or a subscription in
 *  a space one moderates (`spaces`), one's feeds (`calendar.feed` in `/auth/me`) and
 *  one's connected calendars (`calendar.sync`, whenever a listed calendar is
 *  `external`, or whenever she holds an account at all: accounts kept while syncing is
 *  off, linked or not, can still be paused or let go, R17-7, M10b-C-8). Nothing is
 *  shown when nothing is offered. */
export function CalendarActions({
  spaces,
  zone,
  linked = false,
}: {
  spaces: SpaceChoice[]
  zone: string
  /** Some listed calendar is `external` (linked at a provider). */
  linked?: boolean
}) {
  const { t } = useTranslation()
  const feeds = usePermission('calendar.feed')
  const syncs = usePermission('calendar.sync')
  const holds = useHasAccounts({ enabled: !syncs && !linked })
  const accounts = syncs || linked || holds
  const [open, setOpen] = useState<'create' | 'subscribe' | 'feeds' | null>(null)
  const show = (which: typeof open) => (next: boolean) => setOpen(next ? which : null)
  const moderates = spaces.length > 0
  if (!moderates && !feeds && !accounts) return null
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
          {moderates && (
            <DropdownMenuItem onSelect={() => setOpen('create')}>
              <Plus aria-hidden />
              {t('calendar.manage.create')}
            </DropdownMenuItem>
          )}
          {moderates && (
            <DropdownMenuItem onSelect={() => setOpen('subscribe')}>
              <Rss aria-hidden />
              {t('calendar.subscriptions.create')}
            </DropdownMenuItem>
          )}
          {accounts && (
            <DropdownMenuItem asChild>
              <Link to="/calendar/accounts">
                <CalendarSync aria-hidden />
                {t('calendar.manage.accounts')}
              </Link>
            </DropdownMenuItem>
          )}
          {feeds && (
            <DropdownMenuItem onSelect={() => setOpen('feeds')}>
              <Share2 aria-hidden />
              {t('calendar.feeds.menu')}
            </DropdownMenuItem>
          )}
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
      {feeds && <FeedsDialog open={open === 'feeds'} onOpenChange={show('feeds')} />}
    </>
  )
}

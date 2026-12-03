import { Archive, Download, MoreHorizontal, Pencil, Rss, Unlink, Upload } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ReleaseDialog } from '../accounts/ReleaseDialog'
import type { CalendarGroup } from '../CalendarList'
import { ImportDialog } from '../transfer/ImportDialog'
import { SubscriptionDialog } from '../subscriptions/SubscriptionDialog'
import { calendarExportUrl } from '../transfer/queries'
import { ArchiveCalendarDialog } from './ArchiveCalendarDialog'
import { EditCalendarDialog } from './EditCalendarDialog'

type Listed = CalendarGroup['calendars'][number]

/** What one may do with one listed calendar: export it (everyone who reads it); with
 *  `moderate` change it, archive it (never a default, never a linked calendar: 409
 *  `calendar.unlink_first`), import into it (a local calendar only) and look after its
 *  subscription (a subscription's calendar). My own linked calendar is let go instead
 *  („Verknüpfung lösen …“, task 17), its events kept or removed. */
export function CalendarMenu({ calendar }: { calendar: Listed }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<
    'import' | 'edit' | 'archive' | 'subscription' | 'unlink' | null
  >(null)
  const show = (which: typeof open) => (next: boolean) => setOpen(next ? which : null)
  const moderate = Boolean(calendar.abilities?.moderate)
  const local = calendar.source.kind === 'local'
  const subscribed = moderate && calendar.source.kind === 'subscription'
  const archivable = moderate && !calendar.source.is_default && calendar.source.kind !== 'external'
  const link = calendar.link
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="size-7 shrink-0"
            aria-label={t('calendar.menu.label', { name: calendar.label })}
          >
            <MoreHorizontal aria-hidden />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem asChild>
            <a href={calendarExportUrl(calendar.id)} download>
              <Download aria-hidden />
              {t('calendar.transfer.export')}
            </a>
          </DropdownMenuItem>
          {moderate && local && (
            <DropdownMenuItem onSelect={() => setOpen('import')}>
              <Upload aria-hidden />
              {t('calendar.transfer.import')}
            </DropdownMenuItem>
          )}
          {subscribed && (
            <DropdownMenuItem onSelect={() => setOpen('subscription')}>
              <Rss aria-hidden />
              {t('calendar.subscriptions.manage')}
            </DropdownMenuItem>
          )}
          {moderate && (
            <DropdownMenuItem onSelect={() => setOpen('edit')}>
              <Pencil aria-hidden />
              {t('calendar.manage.edit')}
            </DropdownMenuItem>
          )}
          {archivable && (
            <DropdownMenuItem onSelect={() => setOpen('archive')}>
              <Archive aria-hidden />
              {t('calendar.manage.archiveItem')}
            </DropdownMenuItem>
          )}
          {link && (
            <DropdownMenuItem onSelect={() => setOpen('unlink')}>
              <Unlink aria-hidden />
              {t('calendar.manage.unlinkItem')}
            </DropdownMenuItem>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      {moderate && local && (
        <ImportDialog
          calendarId={calendar.id}
          name={calendar.label}
          open={open === 'import'}
          onOpenChange={show('import')}
        />
      )}
      {subscribed && (
        <SubscriptionDialog
          calendarId={calendar.id}
          spaceId={calendar.source.space_id}
          label={calendar.label}
          open={open === 'subscription'}
          onOpenChange={show('subscription')}
        />
      )}
      {moderate && (
        <EditCalendarDialog
          calendar={calendar.source}
          label={calendar.label}
          open={open === 'edit'}
          onOpenChange={show('edit')}
        />
      )}
      {link && (
        <ReleaseDialog
          target={{
            kind: 'link',
            id: link.id,
            name: calendar.label,
            copies: calendar.account?.copy_link_id === link.id,
          }}
          open={open === 'unlink'}
          onOpenChange={show('unlink')}
        />
      )}
      {archivable && (
        <ArchiveCalendarDialog
          calendar={calendar.source}
          label={calendar.label}
          open={open === 'archive'}
          onOpenChange={show('archive')}
        />
      )}
    </>
  )
}

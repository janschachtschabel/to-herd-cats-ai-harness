import { Archive, Download, MoreHorizontal, Pencil, Upload } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { CalendarGroup } from '../CalendarList'
import { ImportDialog } from '../transfer/ImportDialog'
import { calendarExportUrl } from '../transfer/queries'
import { ArchiveCalendarDialog } from './ArchiveCalendarDialog'
import { EditCalendarDialog } from './EditCalendarDialog'

type Listed = CalendarGroup['calendars'][number]

/** What one may do with one listed calendar: export it (everyone who reads it); with
 *  `moderate` change it, archive it (never a default) and import into it (a local
 *  calendar only). */
export function CalendarMenu({ calendar }: { calendar: Listed }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'import' | 'edit' | 'archive' | null>(null)
  const show = (which: typeof open) => (next: boolean) => setOpen(next ? which : null)
  const moderate = Boolean(calendar.abilities?.moderate)
  const local = calendar.source.kind === 'local'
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
          {moderate && (
            <DropdownMenuItem onSelect={() => setOpen('edit')}>
              <Pencil aria-hidden />
              {t('calendar.manage.edit')}
            </DropdownMenuItem>
          )}
          {moderate && !calendar.source.is_default && (
            <DropdownMenuItem onSelect={() => setOpen('archive')}>
              <Archive aria-hidden />
              {t('calendar.manage.archiveItem')}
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
      {moderate && (
        <EditCalendarDialog
          calendar={calendar.source}
          label={calendar.label}
          open={open === 'edit'}
          onOpenChange={show('edit')}
        />
      )}
      {moderate && !calendar.source.is_default && (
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

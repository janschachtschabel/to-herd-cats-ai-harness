import { Download, MoreHorizontal, Upload } from 'lucide-react'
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

type Listed = CalendarGroup['calendars'][number]

/** What one may do with one listed calendar: export it (everyone who reads it); import
 *  into it (`moderate`, a local calendar only). */
export function CalendarMenu({ calendar }: { calendar: Listed }) {
  const { t } = useTranslation()
  const [importing, setImporting] = useState(false)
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
            <DropdownMenuItem onSelect={() => setImporting(true)}>
              <Upload aria-hidden />
              {t('calendar.transfer.import')}
            </DropdownMenuItem>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      {moderate && local && (
        <ImportDialog
          calendarId={calendar.id}
          name={calendar.label}
          open={importing}
          onOpenChange={setImporting}
        />
      )}
    </>
  )
}

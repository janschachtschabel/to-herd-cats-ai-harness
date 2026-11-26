import { Plus, Settings2 } from 'lucide-react'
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
import { CreateCalendarDialog } from './CreateCalendarDialog'

/** The page's own actions beside „Neuer Termin“: a new calendar in a space one
 *  moderates (`spaces`). Nothing is shown when nothing is offered. */
export function CalendarActions({ spaces, zone }: { spaces: SpaceChoice[]; zone: string }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'create' | null>(null)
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
        </DropdownMenuContent>
      </DropdownMenu>
      <CreateCalendarDialog
        open={open === 'create'}
        spaces={spaces}
        zone={zone}
        onOpenChange={(next) => setOpen(next ? 'create' : null)}
      />
    </>
  )
}

import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useSpaces } from '@/features/spaces/queries'
import { makesPages } from '../abilities'
import { CopyDialog } from '../copy/CopyDialog'
import type { DriveLink } from '../queries'
import { TakeOverDialog } from '../takeover/TakeOverDialog'

/** What a file is brought into the wiki by, for whoever edits pages somewhere: as a
 *  page of its own (offered for every file: the dialog says when its type cannot be
 *  taken over, review M11 R7-4) and, for a file with bytes of its own (`copyable`, the
 *  server's word), as an attachment of a page. `fileId`: one below the linked folder,
 *  null for the linked file itself. */
export function FileActions({
  link,
  fileId,
  file,
  variant = 'ghost',
}: {
  link: DriveLink
  fileId: string | null
  file: { convertible: boolean; copyable: boolean }
  variant?: 'ghost' | 'outline'
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'page' | 'attachment' | null>(null)
  const spaces = useSpaces().items.filter((space) => makesPages(space.my_role))
  if (spaces.length === 0) return null
  const shared = {
    link,
    fileId,
    spaces,
    open: true,
    onOpenChange: (on: boolean) => !on && setOpen(null),
  }
  return (
    <>
      <Button size="sm" variant={variant} onClick={() => setOpen('page')}>
        {t('drive.takeover.open')}
      </Button>
      {file.copyable && (
        <Button size="sm" variant={variant} onClick={() => setOpen('attachment')}>
          {t('drive.copy.open')}
        </Button>
      )}
      {open === 'page' && (
        <TakeOverDialog {...shared} convertible={file.convertible} copyable={file.copyable} />
      )}
      {open === 'attachment' && <CopyDialog {...shared} />}
    </>
  )
}

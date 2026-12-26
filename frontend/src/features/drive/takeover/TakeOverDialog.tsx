import { Link } from '@tanstack/react-router'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import type { Schemas, Space } from '@/lib/api'
import { useLockNote } from '../links/useLockNote'
import type { DriveLink } from '../queries'
import { useTakeOver } from './queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'

type TakenOver = Schemas['DriveTakeOverOut']

/** „Als Seite übernehmen“: the linked file (or `fileId`, one below a linked folder)
 *  copied now as a draft page in a space where she makes pages (`spaces`), carrying a
 *  link to its source. A type that does not convert (`convertible`, the server's word
 *  of the link or the listed item, review M11 R7-4) says so before anything is asked, and
 *  points to the copy as an attachment where the file has bytes (`copyable`);
 *  a locked file, or a space without AI, makes a locked page (`useLockNote`, said before and after); another space than the
 *  link's is reached only through her own connection (said too). */
export function TakeOverDialog({
  link,
  fileId,
  convertible,
  copyable,
  spaces,
  open,
  onOpenChange,
}: {
  link: DriveLink
  fileId: string | null
  convertible: boolean
  copyable: boolean
  spaces: Space[]
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const nameOf = useSpaceName()
  const takeOver = useTakeOver(link.id)
  const lockNote = useLockNote(link)
  const ownSpace = spaces.find((space) => space.id === link.space_id)
  const [spaceId, setSpaceId] = useState(ownSpace?.id ?? spaces[0]?.id ?? '')
  const [made, setMade] = useState<TakenOver | null>(null)
  const send = () =>
    takeOver.mutate(
      { space_id: spaceId, ...(fileId ? { file_id: fileId } : {}) },
      { onSuccess: setMade },
    )
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t('drive.takeover.title')}</DialogTitle>
          <DialogDescription>{t('drive.takeover.description')}</DialogDescription>
        </DialogHeader>
        {made ? (
          <Made made={made} onClose={() => onOpenChange(false)} />
        ) : !convertible ? (
          <div role="status" className="flex flex-col gap-1 text-sm">
            <p>{t('drive.takeover.notConvertible')}</p>
            {copyable && <p>{t('drive.takeover.copyInstead')}</p>}
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            <Field label={t('drive.takeover.space')}>
              {(props) => (
                <NativeSelect
                  {...props}
                  value={spaceId}
                  onChange={(event) => setSpaceId(event.target.value)}
                >
                  {spaces.map((space) => (
                    <option key={space.id} value={space.id}>
                      {nameOf(space)}
                    </option>
                  ))}
                </NativeSelect>
              )}
            </Field>
            {spaceId !== link.space_id && (
              <p className="text-xs text-muted-foreground">{t('drive.takeover.otherSpace')}</p>
            )}
            <p className="text-sm text-muted-foreground">{t(`drive.takeover.${lockNote}`)}</p>
            <SaveError error={takeOver.error} />
            <FormActions>
              <Button variant="outline" onClick={() => onOpenChange(false)}>
                {t('actions.cancel')}
              </Button>
              <Button disabled={takeOver.isPending || !spaceId} onClick={send}>
                {t('drive.takeover.submit')}
              </Button>
            </FormActions>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}

function Made({ made, onClose }: { made: TakenOver; onClose: () => void }) {
  const { t } = useTranslation()
  return (
    <div role="status" className="flex flex-col gap-2 text-sm">
      <p>{t('drive.takeover.made', { title: made.page.title })}</p>
      {made.page.no_ai && <p>{t('drive.takeover.madeLocked')}</p>}
      {made.truncated && <p>{t('drive.takeover.truncated')}</p>}
      <FormActions>
        <Button variant="outline" onClick={onClose}>
          {t('actions.close')}
        </Button>
        <Button asChild>
          <Link
            to="/spaces/$spaceId/p/$"
            params={{ spaceId: made.page.space_id, _splat: made.page.path }}
          >
            {t('drive.takeover.openPage')}
          </Link>
        </Button>
      </FormActions>
    </div>
  )
}

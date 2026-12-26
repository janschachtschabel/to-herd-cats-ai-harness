import { Link } from '@tanstack/react-router'
import { useMemo, useState } from 'react'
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
import { useDialogFocus } from '@/features/shared/dialogFocus'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { PageOptions } from '@/features/wiki/PageParentSelect'
import { useTree } from '@/features/wiki/queries'
import { buildTree, flattenTree } from '@/features/wiki/tree'
import type { Attachment, Space } from '@/lib/api'
import { useLockNote } from '../links/useLockNote'
import type { DriveLink } from '../queries'
import { useCopyFile } from './queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'

type Made = { file: Attachment; page: string }

/** „Als Anhang kopieren“: the linked file (or `fileId`, one below a linked folder)
 *  copied now to a page of a space where she edits pages (`spaces`). It starts at the
 *  page the link hangs on; elsewhere a page has to be chosen. It says when the copy
 *  will be locked for AI and when it leaves the link's space (then only her own
 *  connection opens the file). While it runs a status line says so and that closing the
 *  dialog does not stop it: the request goes on and the page's files are read again
 *  (`useCopyFile`), only its result is then not shown (review M5 RA9-5). */
export function CopyDialog({
  link,
  fileId,
  spaces,
  open,
  onOpenChange,
}: {
  link: DriveLink
  fileId: string | null
  spaces: Space[]
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const focus = useDialogFocus()
  const copy = useCopyFile(link.id)
  const [made, setMade] = useState<Made | null>(null)
  const close = () => onOpenChange(false)
  return (
    <Dialog open={open} onOpenChange={(next) => !next && close()}>
      <DialogContent className="sm:max-w-md" {...focus}>
        <DialogHeader>
          <DialogTitle>{t('drive.copy.title')}</DialogTitle>
          <DialogDescription>{t('drive.copy.description')}</DialogDescription>
        </DialogHeader>
        {made ? (
          <Copied made={made} onClose={close} />
        ) : (
          <CopyForm
            link={link}
            spaces={spaces}
            copy={copy}
            onCancel={close}
            onSend={(pageId, page) =>
              copy.mutate(
                { page_id: pageId, ...(fileId ? { file_id: fileId } : {}) },
                { onSuccess: (file) => setMade({ file, page }) },
              )
            }
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function CopyForm({
  link,
  spaces,
  copy,
  onCancel,
  onSend,
}: {
  link: DriveLink
  spaces: Space[]
  copy: ReturnType<typeof useCopyFile>
  onCancel: () => void
  onSend: (pageId: string, title: string) => void
}) {
  const { t } = useTranslation()
  const nameOf = useSpaceName()
  const home = spaces.some((space) => space.id === link.space_id)
  const [spaceId, setSpaceId] = useState(home ? link.space_id : (spaces[0]?.id ?? ''))
  const [pageId, setPageId] = useState(home ? (link.page_id ?? '') : '')
  const tree = useTree(spaceId)
  const lockNote = useLockNote(link)
  const options = useMemo(() => flattenTree(buildTree(tree.data ?? [])), [tree.data])
  // What is sent is what the field shows: only a page the list holds.
  const chosen = options.find((option) => option.node.id === pageId)?.node
  return (
    <form
      noValidate
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        if (chosen && !copy.isPending) onSend(chosen.id, chosen.title)
      }}
    >
      <Field label={t('drive.copy.space')}>
        {(props) => (
          <NativeSelect
            {...props}
            value={spaceId}
            onChange={(event) => {
              setSpaceId(event.target.value)
              setPageId(event.target.value === link.space_id ? (link.page_id ?? '') : '')
            }}
          >
            {spaces.map((space) => (
              <option key={space.id} value={space.id}>
                {nameOf(space)}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
      <Field label={t('drive.copy.page')} hint={t('drive.copy.pageHint')}>
        {(props) => (
          <NativeSelect
            {...props}
            value={chosen?.id ?? ''}
            onChange={(event) => setPageId(event.target.value)}
          >
            <option value="" disabled>
              {t(tree.isPending ? 'states.loading' : 'drive.copy.choosePage')}
            </option>
            <PageOptions options={options} />
          </NativeSelect>
        )}
      </Field>
      {(tree.isError || (tree.isSuccess && options.length === 0)) && (
        <p role="status" className="text-sm text-muted-foreground">
          {t(tree.isError ? 'drive.copy.pagesFailed' : 'drive.copy.noPages')}
        </p>
      )}
      {spaceId !== link.space_id && (
        <p className="text-xs text-muted-foreground">{t('drive.copy.otherSpace')}</p>
      )}
      <p className="text-sm text-muted-foreground">{t(`drive.copy.${lockNote}`)}</p>
      <SaveError error={copy.error} />
      <p role="status" className="text-sm">
        {copy.isPending && t('drive.copy.running')}
      </p>
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t(copy.isPending ? 'actions.close' : 'actions.cancel')}
        </Button>
        <Button type="submit" disabled={copy.isPending || !chosen}>
          {t(copy.isPending ? 'drive.copy.submitting' : 'drive.copy.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

function Copied({ made, onClose }: { made: Made; onClose: () => void }) {
  const { t } = useTranslation()
  return (
    <div role="status" className="flex flex-col gap-2 text-sm">
      <p>{t('drive.copy.made', { filename: made.file.filename, page: made.page })}</p>
      {made.file.no_ai && <p>{t('drive.copy.madeLocked')}</p>}
      <FormActions>
        <Button variant="outline" onClick={onClose}>
          {t('actions.close')}
        </Button>
        <Button asChild>
          <Link to="/go/page/$pageId" params={{ pageId: made.file.page_id }} onClick={onClose}>
            {t('drive.copy.openPage')}
          </Link>
        </Button>
      </FormActions>
    </div>
  )
}

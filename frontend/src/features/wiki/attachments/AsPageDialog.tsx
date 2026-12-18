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
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { useDialogFocus } from '@/features/shared/dialogFocus'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { ApiError, type Attachment, type Schemas, type Space, type WikiPage } from '@/lib/api'
import { PageParentSelect } from '../PageParentSelect'
import { useTree } from '../queries'
import { buildTree, flattenTree } from '../tree'
import { titleFrom } from './conversion'
import { useAttachmentAsPage } from './queries'

type Made = Schemas['AttachmentPageOut']

/** „Als Seite anlegen“: a draft made from a converted file's text in a space where she
 *  makes pages (`spaces`), below a page of that space. It starts in the file's space,
 *  below the file's page, titled by the file's name; it says when the page will be
 *  locked for AI and when the text was cut, before and after. A refusal keeps what she
 *  typed (a 409 reads the file list again and says so). */
export function AsPageDialog({
  attachment,
  page,
  spaces,
  open,
  onOpenChange,
}: {
  attachment: Attachment
  page: WikiPage
  spaces: Space[]
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const focus = useDialogFocus()
  const [made, setMade] = useState<Made | null>(null)
  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) setMade(null)
        onOpenChange(next)
      }}
    >
      <DialogContent className="sm:max-w-md" {...focus}>
        <DialogHeader>
          <DialogTitle>{t('wiki.attachments.conversion.asPageTitle')}</DialogTitle>
          <DialogDescription>
            {t('wiki.attachments.conversion.asPageDescription')}
          </DialogDescription>
        </DialogHeader>
        {made ? (
          <MadePage made={made} onClose={() => onOpenChange(false)} />
        ) : (
          open && (
            <AsPageForm
              attachment={attachment}
              page={page}
              spaces={spaces}
              onMade={setMade}
              onCancel={() => onOpenChange(false)}
            />
          )
        )}
      </DialogContent>
    </Dialog>
  )
}

function AsPageForm({
  attachment,
  page,
  spaces,
  onMade,
  onCancel,
}: {
  attachment: Attachment
  page: WikiPage
  spaces: Space[]
  onMade: (made: Made) => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const asPage = useAttachmentAsPage(attachment)
  const home = spaces.some((space) => space.id === page.space_id)
  const [spaceId, setSpaceId] = useState(home ? page.space_id : (spaces[0]?.id ?? ''))
  const [parentId, setParentId] = useState<string | null>(home ? page.id : null)
  const [title, setTitle] = useState(titleFrom(attachment.filename))
  const tree = useTree(spaceId)
  const options = useMemo(() => flattenTree(buildTree(tree.data ?? [])), [tree.data])
  const locked = attachment.no_ai || page.no_ai
  const conflict = asPage.error instanceof ApiError && asPage.error.status === 409
  const send = () =>
    asPage.mutate(
      { space_id: spaceId, parent_id: parentId, title: title.trim() || null },
      { onSuccess: onMade },
    )
  return (
    <form
      noValidate
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        send()
      }}
    >
      <Field label={t('wiki.attachments.conversion.space')}>
        {(props) => (
          <NativeSelect
            {...props}
            value={spaceId}
            onChange={(event) => {
              setSpaceId(event.target.value)
              setParentId(event.target.value === page.space_id ? page.id : null)
            }}
          >
            {spaces.map((space) => (
              <option key={space.id} value={space.id}>
                {space.name}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
      <Field label={t('wiki.attachments.conversion.parent')}>
        {(props) => (
          <PageParentSelect
            {...props}
            options={options}
            // A parent not loaded yet shows as the top until the tree is there.
            value={options.some((o) => o.node.id === parentId) ? parentId : null}
            onChange={setParentId}
          />
        )}
      </Field>
      <Field
        label={t('wiki.attachments.conversion.title')}
        hint={t('wiki.attachments.conversion.titleHelp')}
      >
        {(props) => (
          <Input {...props} value={title} onChange={(event) => setTitle(event.target.value)} />
        )}
      </Field>
      <p className="text-sm text-muted-foreground">
        {t(locked ? 'wiki.attachments.conversion.willLock' : 'wiki.attachments.conversion.mayLock')}
      </p>
      {attachment.conversion?.truncated && (
        <p className="text-sm text-muted-foreground">
          {t('wiki.attachments.conversion.truncatedNote')}
        </p>
      )}
      <SaveError error={asPage.error} />
      {conflict && (
        <p role="status" className="text-sm">
          {t('wiki.attachments.conversion.reloaded')}
        </p>
      )}
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={asPage.isPending || !spaceId}>
          {t('wiki.attachments.conversion.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

function MadePage({ made, onClose }: { made: Made; onClose: () => void }) {
  const { t } = useTranslation()
  return (
    <div role="status" className="flex flex-col gap-2 text-sm">
      <p>{t('wiki.attachments.conversion.made', { title: made.page.title })}</p>
      {made.page.no_ai && <p>{t('wiki.attachments.conversion.madeLocked')}</p>}
      {made.truncated && <p>{t('wiki.attachments.conversion.madeTruncated')}</p>}
      <FormActions>
        <Button variant="outline" onClick={onClose}>
          {t('actions.close')}
        </Button>
        <Button asChild>
          <Link
            to="/spaces/$spaceId/p/$"
            params={{ spaceId: made.page.space_id, _splat: made.page.path }}
          >
            {t('wiki.attachments.conversion.openPage')}
          </Link>
        </Button>
      </FormActions>
    </div>
  )
}

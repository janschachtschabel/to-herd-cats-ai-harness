import { Link, useNavigate } from '@tanstack/react-router'
import {
  Bot,
  BotOff,
  Download,
  FileCode,
  FilePlus,
  FolderInput,
  History,
  Link2,
  ListTree,
  MoreHorizontal,
  Pencil,
  Send,
  TextCursorInput,
  Trash2,
} from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { PageAiLockDialog } from '@/features/ai/PageAiLockDialog'
import { copyLink } from '@/features/shared/copyLink'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import type { WikiPage } from '@/lib/api'
import { notifyWithUndo } from '@/lib/undo'
import { canPublish } from './abilities'
import { MovePageDialog } from './MovePageDialog'
import { PropertiesDialog } from './properties/PropertiesDialog'
import { usePublishPage } from './queries'
import { RenamePageDialog } from './RenamePageDialog'
import { pageExportUrl } from './transfer/queries'
import { TemplateMenuItem } from './templates/TemplateMenuItem'
import { useRestorePage, useTrashPage } from './trash/queries'
import { isMemory } from './tree'
import { useWiki } from './WikiContext'
import { WikiError } from './WikiError'

type Open = 'rename' | 'properties' | 'move' | 'trash' | 'aiLock' | null

/** What one may do with the page; each action shown only with the right for it. */
export function PageActions({ page }: { page: WikiPage }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { space, me, abilities, createPage } = useWiki()
  const [open, setOpen] = useState<Open>(null)
  const publish = usePublishPage(page)
  const trash = useTrashPage(page)
  const restore = useRestorePage(page.space_id)
  const canLockAi = abilities.moderate // governance: `page.moderate`, no `ai.use` needed
  const close = (next: boolean) => !next && setOpen(null)
  const params = { spaceId: space.id, _splat: page.path }

  return (
    <div className="flex flex-col items-end gap-2">
      <div className="flex flex-wrap justify-end gap-2">
        {abilities.edit && (
          <Button variant="outline" asChild>
            <Link to="/spaces/$spaceId/p/$" params={params} search={{ view: 'live' }}>
              <Pencil aria-hidden />
              {t('wiki.actions.edit')}
            </Link>
          </Button>
        )}
        {canPublish(abilities, page, me) && (
          <Button onClick={() => publish.mutate()} disabled={publish.isPending}>
            <Send aria-hidden />
            {t('wiki.actions.publish')}
          </Button>
        )}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" aria-label={t('wiki.actions.more')}>
              <MoreHorizontal aria-hidden />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            {abilities.edit && (
              <>
                <DropdownMenuItem asChild>
                  <Link to="/spaces/$spaceId/p/$" params={params} search={{ view: 'edit' }}>
                    <FileCode aria-hidden />
                    {t('wiki.actions.editMarkdown')}
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link to="/spaces/$spaceId/p/$" params={params} search={{ view: 'versions' }}>
                    <History aria-hidden />
                    {t('wiki.actions.versions')}
                  </Link>
                </DropdownMenuItem>
              </>
            )}
            {/* By its id: it holds when the page is renamed or moved; `file`: the page
                itself, without its discussion. */}
            <DropdownMenuItem onSelect={() => void copyLink(t, `/go/page/${page.id}?file=true`)}>
              <Link2 aria-hidden />
              {t('copyLink.action')}
            </DropdownMenuItem>
            <DropdownMenuItem asChild>
              <a href={pageExportUrl(page.id)} download>
                <Download aria-hidden />
                {t('wiki.actions.exportPage')}
              </a>
            </DropdownMenuItem>
            {abilities.create && (
              <DropdownMenuItem onSelect={() => createPage({ parentId: page.id })}>
                <FilePlus aria-hidden />
                {t('wiki.actions.createChild')}
              </DropdownMenuItem>
            )}
            {abilities.edit && (
              <>
                <DropdownMenuSeparator />
                <DropdownMenuItem onSelect={() => setOpen('rename')}>
                  <TextCursorInput aria-hidden />
                  {t('wiki.actions.rename')}
                </DropdownMenuItem>
                {/* They come with a note from Obsidian: nobody starts them here. */}
                {page.properties !== '' && (
                  <DropdownMenuItem onSelect={() => setOpen('properties')}>
                    <ListTree aria-hidden />
                    {t('wiki.properties.action')}
                  </DropdownMenuItem>
                )}
                <DropdownMenuItem onSelect={() => setOpen('move')}>
                  <FolderInput aria-hidden />
                  {t('wiki.actions.move')}
                </DropdownMenuItem>
                {!isMemory(page) && <TemplateMenuItem page={page} />}
              </>
            )}
            {canLockAi && (
              <>
                <DropdownMenuSeparator />
                <DropdownMenuItem onSelect={() => setOpen('aiLock')}>
                  {page.no_ai ? <Bot aria-hidden /> : <BotOff aria-hidden />}
                  {page.no_ai ? t('ai.lock.unlockPage') : t('ai.lock.lockPage')}
                </DropdownMenuItem>
              </>
            )}
            {abilities.trash && (
              <>
                <DropdownMenuSeparator />
                <DropdownMenuItem variant="destructive" onSelect={() => setOpen('trash')}>
                  <Trash2 aria-hidden />
                  {t('wiki.actions.trash')}
                </DropdownMenuItem>
              </>
            )}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <WikiError error={publish.error} />
      {abilities.edit && (
        <>
          <RenamePageDialog page={page} open={open === 'rename'} onOpenChange={close} />
          <PropertiesDialog page={page} open={open === 'properties'} onOpenChange={close} />
          <MovePageDialog page={page} open={open === 'move'} onOpenChange={close} />
        </>
      )}
      {canLockAi && <PageAiLockDialog page={page} open={open === 'aiLock'} onOpenChange={close} />}
      {abilities.trash && (
        <ConfirmDialog
          open={open === 'trash'}
          title={t('wiki.trash.confirmTitle')}
          text={t('wiki.trash.confirmText', { title: page.title })}
          confirmLabel={t('wiki.actions.trash')}
          destructive
          pending={trash.isPending}
          error={trash.error}
          errorView={<WikiError error={trash.error} />}
          onOpenChange={close}
          onConfirm={() =>
            trash.mutate(undefined, {
              onSuccess: () => {
                setOpen(null)
                void navigate({ to: '/spaces/$spaceId', params: { spaceId: space.id } })
                notifyWithUndo(t, {
                  id: `trash:${page.id}`,
                  text: t('wiki.trash.done', { title: page.title }),
                  undone: t('wiki.trash.restored', { title: page.title }),
                  undo: () => restore.mutateAsync(page.id),
                })
              },
            })
          }
        />
      )}
    </div>
  )
}

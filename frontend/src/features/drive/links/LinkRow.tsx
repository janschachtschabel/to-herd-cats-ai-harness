import { ExternalLink, FileText, Folder } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useSpaces } from '@/features/spaces/queries'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { formatDateTime } from '@/lib/format'
import { makesPages, type DriveAbilities } from '../abilities'
import { useLinkMutations } from '../mutations'
import type { DriveLink } from '../queries'
import { FolderBrowser } from '../pick/FolderBrowser'
import { TakeOverDialog } from '../takeover/TakeOverDialog'
import { Details } from './Details'

type Open = 'details' | 'content' | null

/** One linked file or folder: its title (as attached), „Bei Google öffnen“ (Google
 *  decides who may), its AI lock or that the same file is locked elsewhere (never
 *  where). Opening the details or a folder's content asks Google; the take-over offers
 *  itself for a type that converts. Whoever may edit the target refreshes the title,
 *  walks a folder again and detaches (a locked link only with `drive.moderate`); the
 *  lock is `drive.moderate`'s. */
export function LinkRow({
  link,
  abilities,
  editable,
}: {
  link: DriveLink
  abilities: DriveAbilities
  editable: boolean
}) {
  const { t, i18n } = useTranslation()
  const [open, setOpen] = useState<Open>(null)
  // Offered for every file: the dialog says when its type cannot be taken over (R7-4).
  const [taking, setTaking] = useState<{ fileId: string | null; convertible: boolean } | null>(null)
  const [detaching, setDetaching] = useState(false)
  const { refreshTitle, rewalk, lock, detach } = useLinkMutations()
  const pageSpaces = useSpaces().items.filter((space) => makesPages(space.my_role))
  const folder = link.kind === 'folder'
  const Icon = folder ? Folder : FileText
  const toggle = (which: Open) => setOpen((was) => (was === which ? null : which))
  const failed = refreshTitle.error ?? rewalk.error ?? lock.error
  return (
    <li aria-label={link.title} className="flex flex-col gap-2 px-3 py-2 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Icon aria-hidden className="size-4 shrink-0 text-muted-foreground" />
        <span className="min-w-0 flex-1 font-medium break-words">{link.title}</span>
        {link.no_ai && <Badge variant="outline">{t('drive.links.locked')}</Badge>}
        {!link.no_ai && link.locked_elsewhere && (
          <Badge variant="outline">{t('drive.links.lockedElsewhere')}</Badge>
        )}
        <a
          href={link.web_link}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-xs hover:underline"
        >
          <ExternalLink aria-hidden className="size-3" />
          {t('drive.links.openAtGoogle')}
        </a>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          variant="ghost"
          aria-expanded={open === 'details'}
          onClick={() => toggle('details')}
        >
          {t('drive.links.details')}
        </Button>
        {folder && (
          <Button
            size="sm"
            variant="ghost"
            aria-expanded={open === 'content'}
            onClick={() => toggle('content')}
          >
            {t('drive.links.content')}
          </Button>
        )}
        {!folder && pageSpaces.length > 0 && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setTaking({ fileId: null, convertible: link.convertible })}
          >
            {t('drive.takeover.open')}
          </Button>
        )}
        {editable && (
          <Button
            size="sm"
            variant="ghost"
            disabled={refreshTitle.isPending}
            onClick={() => refreshTitle.mutate(link)}
          >
            {t('drive.links.refreshTitle')}
          </Button>
        )}
        {editable && folder && (
          <Button
            size="sm"
            variant="ghost"
            disabled={rewalk.isPending}
            onClick={() => rewalk.mutate(link)}
          >
            {t('drive.links.rewalk')}
          </Button>
        )}
        {abilities.moderate && (
          <Button
            size="sm"
            variant="ghost"
            disabled={lock.isPending}
            onClick={() => lock.mutate({ link, noAi: !link.no_ai })}
          >
            {link.no_ai ? t('drive.links.unlock') : t('drive.links.lock')}
          </Button>
        )}
        {editable && (!link.no_ai || abilities.moderate) && (
          <Button size="sm" variant="ghost" onClick={() => setDetaching(true)}>
            {t('drive.links.detach')}
          </Button>
        )}
      </div>
      {folder && link.walked_at && (
        <p className="text-xs text-muted-foreground">
          {link.walk_truncated
            ? t('drive.links.walkedPart', { when: formatDateTime(link.walked_at, i18n.language) })
            : t('drive.links.walked', { when: formatDateTime(link.walked_at, i18n.language) })}
        </p>
      )}
      <SaveError
        error={failed}
        onReload={() => {
          refreshTitle.reset()
          rewalk.reset()
          lock.reset()
        }}
      />
      {open === 'details' && <Details link={link} />}
      {open === 'content' && (
        <FolderBrowser
          link={link}
          actions={(item) =>
            item.kind !== 'folder' && pageSpaces.length > 0 ? (
              <Button
                size="sm"
                variant="outline"
                onClick={() => setTaking({ fileId: item.id, convertible: item.convertible })}
              >
                {t('drive.takeover.open')}
              </Button>
            ) : null
          }
        />
      )}
      {taking && (
        <TakeOverDialog
          link={link}
          fileId={taking.fileId}
          convertible={taking.convertible}
          spaces={pageSpaces}
          open
          onOpenChange={(on) => !on && setTaking(null)}
        />
      )}
      <ConfirmDialog
        open={detaching}
        onOpenChange={(on) => {
          setDetaching(on)
          if (!on) detach.reset()
        }}
        title={t('drive.links.detachTitle', { title: link.title })}
        text={t('drive.links.detachText')}
        confirmLabel={t('drive.links.detach')}
        destructive
        pending={detach.isPending}
        error={detach.error}
        onConfirm={() => detach.mutate(link, { onSuccess: () => setDetaching(false) })}
      />
    </li>
  )
}

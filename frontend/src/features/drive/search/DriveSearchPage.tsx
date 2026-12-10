import { Link } from '@tanstack/react-router'
import { ExternalLink, FileText, Folder, Search } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useSpaces } from '@/features/spaces/queries'
import { ErrorState, LoadingState, LoadMore, PageHeader } from '@/features/shared/states'
import { makesPages } from '../abilities'
import { convertible } from '../takeover/convertible'
import { TakeOverDialog } from '../takeover/TakeOverDialog'
import { useDriveSearch, type DriveHit } from './queries'

/** „Drive“, the search's own section (plan M11 decision 9): Google searched below the
 *  linked folders one may read, asked only for a text sent (each ask counts), never
 *  mixed into the internal search. Each hit names the link it was found through. */
export function DriveSearchPage({ q, onSearch }: { q: string; onSearch: (q: string) => void }) {
  const { t } = useTranslation()
  const [text, setText] = useState(q)
  const found = useDriveSearch(q)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    onSearch(text.trim())
  }
  return (
    <div className="max-w-3xl">
      <PageHeader title={t('drive.search.title')} description={t('drive.search.description')} />
      <form role="search" className="mb-4 flex gap-2" onSubmit={submit}>
        <Input
          aria-label={t('drive.search.input')}
          maxLength={200}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <Button type="submit">
          <Search aria-hidden />
          {t('drive.search.go')}
        </Button>
      </form>
      {q === '' ? (
        <p className="text-sm text-muted-foreground">{t('drive.search.hint')}</p>
      ) : found.isPending ? (
        <LoadingState rows={3} />
      ) : found.isError ? (
        <ErrorState error={found.error} onRetry={() => void found.refetch()} />
      ) : (
        <>
          {found.items.length === 0 ? (
            <p role="status" className="text-sm text-muted-foreground">
              {t('drive.search.empty')}
            </p>
          ) : (
            <ul
              aria-label={t('drive.search.results')}
              className="flex flex-col divide-y rounded-lg border"
            >
              {found.items.map((hit) => (
                <HitRow key={`${hit.link.id}:${hit.file.id}`} hit={hit} />
              ))}
            </ul>
          )}
          {found.truncated && (
            <p className="mt-2 text-xs text-muted-foreground">{t('drive.search.truncated')}</p>
          )}
          <LoadMore hasMore={found.hasMore} loading={found.loadingMore} onLoad={found.loadMore} />
        </>
      )}
    </div>
  )
}

function HitRow({ hit }: { hit: DriveHit }) {
  const { t } = useTranslation()
  const [taking, setTaking] = useState(false)
  const pageSpaces = useSpaces().items.filter((space) => makesPages(space.my_role))
  const Icon = hit.file.kind === 'folder' ? Folder : FileText
  return (
    <li className="flex flex-col gap-1 px-3 py-2 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Icon aria-hidden className="size-4 shrink-0 text-muted-foreground" />
        <span className="min-w-0 flex-1 font-medium break-words">{hit.file.name}</span>
        <a
          href={hit.file.web_link}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-xs hover:underline"
        >
          <ExternalLink aria-hidden className="size-3" />
          {t('drive.links.openAtGoogle')}
        </a>
        {hit.file.kind !== 'folder' && pageSpaces.length > 0 && convertible(hit.file.mime) && (
          <Button size="sm" variant="ghost" onClick={() => setTaking(true)}>
            {t('drive.takeover.open')}
          </Button>
        )}
      </div>
      <p className="text-xs text-muted-foreground">
        {t('drive.search.via', { title: hit.link.title })} <Where link={hit.link} />
      </p>
      {taking && (
        <TakeOverDialog
          link={hit.link}
          fileId={hit.file.id}
          mime={hit.file.mime}
          spaces={pageSpaces}
          open
          onOpenChange={(on) => !on && setTaking(false)}
        />
      )}
    </li>
  )
}

/** Where the link hangs: its page or its space (a ticket is named by the link only). */
function Where({ link }: { link: DriveHit['link'] }) {
  const { t } = useTranslation()
  if (link.page_id) {
    return (
      <Link to="/go/page/$pageId" params={{ pageId: link.page_id }} className="underline">
        {t('drive.search.toPage')}
      </Link>
    )
  }
  if (link.target === 'space') {
    return (
      <Link
        to="/spaces/$spaceId/settings"
        params={{ spaceId: link.space_id }}
        className="underline"
      >
        {t('drive.search.toSpace')}
      </Link>
    )
  }
  return null
}

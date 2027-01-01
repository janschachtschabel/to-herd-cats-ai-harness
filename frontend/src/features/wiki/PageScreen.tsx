import { lazy, Suspense, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useNoteOpened } from '@/features/quick/recent'
import { EmptyState, ErrorState, LoadingState } from '@/features/shared/states'
import { ApiError, type WikiPage } from '@/lib/api'
import { PageView } from './PageView'
import { usePageByPath } from './queries'
import { useWiki } from './WikiContext'

export type PageMode = 'edit' | 'live' | 'versions'

// The editors and the version history load only when opened (the live editor brings
// Tiptap and Yjs); reading a page needs none of them.
const MarkdownEditor = lazy(() =>
  import('./editor/MarkdownEditor').then((m) => ({ default: m.MarkdownEditor })),
)
const LiveEditor = lazy(() =>
  import('./collab/LiveEditor').then((m) => ({ default: m.LiveEditor })),
)
const VersionsPanel = lazy(() =>
  import('./versions/VersionsPanel').then((m) => ({ default: m.VersionsPanel })),
)

/** The page at `path`, as reader, Markdown editor, live editor or version history.
 *  Editing modes and the history fall back to reading without page.edit. */
export function PageScreen({ path, mode }: { path: string; mode?: PageMode }) {
  const { t } = useTranslation()
  const { space, abilities, createPage } = useWiki()
  const page = usePageByPath(space.id, path)
  // An editor once open stays until the person leaves it: a refetch that fails or finds
  // the page moved or the right gone must not take the text along (review 1.3.0, B-1).
  // The editor says why it cannot save, and offers the text.
  // It stays on the page it was opened on, too, when another one is made at its address
  // meanwhile: the open session learns by itself that its page moved or is gone.
  const editing = mode === 'live' || mode === 'edit'
  const [opened, setOpened] = useState<{ path: string; page: WikiPage } | null>(null)
  const kept = editing && opened?.path === path ? opened.page : null
  const data = kept && page.data?.id !== kept.id ? kept : page.data
  const open = editing && data && (abilities.edit || kept) ? data : null
  if ((opened?.page ?? null) !== open || (opened && opened.path !== path)) {
    setOpened(open && { path, page: open })
  }
  useNoteOpened('page', data?.id)
  const edit = abilities.edit || kept !== null
  if (!data && !page.isError) return <LoadingState />
  if (!data || (page.isError && !open)) {
    if (page.error instanceof ApiError && page.error.status === 404) {
      return (
        <EmptyState text={t('wiki.page.notFound')}>
          {abilities.create && (
            <Button onClick={() => createPage()}>{t('wiki.create.open')}</Button>
          )}
        </EmptyState>
      )
    }
    return <ErrorState error={page.error} onRetry={() => void page.refetch()} />
  }
  return (
    <Suspense fallback={<LoadingState />}>
      {mode === 'versions' && abilities.edit ? (
        <VersionsPanel page={data} />
      ) : mode === 'edit' && edit ? (
        <MarkdownEditor key={data.id} page={data} />
      ) : mode === 'live' && edit ? (
        <LiveEditor key={data.id} page={data} />
      ) : (
        <PageView page={data} />
      )}
    </Suspense>
  )
}

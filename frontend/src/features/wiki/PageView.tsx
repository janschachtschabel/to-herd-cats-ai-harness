import { useLocation, useSearch } from '@tanstack/react-router'
import { MessageSquare } from 'lucide-react'
import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { LoadingState } from '@/features/shared/states'
import { useWhen } from '@/features/shared/When'
import { formatDateTime } from '@/lib/format'
import type { WikiPage } from '@/lib/api'
import { PageTickets } from '@/features/tickets/links/PageTickets'
import { DriveLinks } from '@/features/drive/links/DriveLinks'
import { pageTarget } from '@/features/drive/target'
import { AiLockBadge } from '@/features/ai/policy/AiLockBadge'
import { PageProposalsHint } from '@/features/proposals/PageProposalsHint'
import { FavoriteButton } from '@/features/quick/FavoriteButton'
import { AgentWritten, MemoryNote } from './AgentWritten'
import { Attachments } from './attachments/Attachments'
import { MarkdownContent } from './MarkdownContent'
import { extractHeadings } from './headings'
import { PageActions } from './PageActions'
import { PageTrail, TableOfContents } from './PageNav'
import { PropertyList } from './properties/PropertyList'
import { ReviewDueNotice } from './review/ReviewDueNotice'
import { PageTags } from './tags/PageTags'
import { WatchButton } from './watch/WatchButton'
import { useWiki } from './WikiContext'

// The discussion brings the conversation view; it loads when opened.
const PageDiscussion = lazy(() =>
  import('@/features/messaging/discussion/PageDiscussion').then((m) => ({
    default: m.PageDiscussion,
  })),
)

/** Apart from the page: its words follow the clock, the text must not be read anew. */
function LastChanged({ at }: { at: string }) {
  const { t, i18n } = useTranslation()
  const when = useWhen()
  return (
    <span title={formatDateTime(at, i18n.language)}>
      {t('wiki.page.updated', { when: when(at) })}
    </span>
  )
}

/** A page as everyone reads it (viewers get exactly this: no live connection), with
 *  its discussion beside it when opened (`?discussion=true` opens it at once). */
export function PageView({ page }: { page: WikiPage }) {
  const { t } = useTranslation()
  const { space, titles, abilities, createPage } = useWiki()
  const headings = useMemo(
    () => extractHeadings(page.content_md, titles),
    [page.content_md, titles],
  )
  const search = useSearch({ strict: false })
  const part = useLocation({ select: (location) => location.hash })
  useEffect(() => {
    // The page arrives after its address: only now is there something to scroll to.
    if (part) document.getElementById(part)?.scrollIntoView()
  }, [part, page.id])
  const [discussing, setDiscussing] = useState(search.discussion === true)
  return (
    <article aria-labelledby="page-title">
      <PageTrail page={page} />
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 id="page-title" className="text-2xl font-semibold tracking-tight break-words">
            {page.title}
          </h2>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            {page.status === 'draft' && <Badge variant="secondary">{t('wiki.page.draft')}</Badge>}
            {page.is_template && <Badge variant="outline">{t('wiki.template.mark')}</Badge>}
            {page.no_ai && <AiLockBadge moderates={abilities.moderate} />}
            <PageTags page={page} />
            <PageProposalsHint pageId={page.id} />
            <LastChanged at={page.updated_at} />
            <AgentWritten page={page} />
          </div>
        </div>
        <div className="flex items-start gap-2 print:hidden">
          <FavoriteButton kind="page" id={page.id} />
          <WatchButton pageId={page.id} />
          {!discussing && (
            <Button variant="outline" onClick={() => setDiscussing(true)}>
              <MessageSquare aria-hidden />
              {t('messaging.discussion.open')}
            </Button>
          )}
          <PageActions page={page} />
        </div>
      </div>
      <MemoryNote page={page} />
      <ReviewDueNotice page={page} />
      <PropertyList page={page} />
      <div
        className={
          discussing
            ? 'grid gap-6 print:block xl:grid-cols-[minmax(0,1fr)_24rem] min-[1800px]:grid-cols-[minmax(0,1fr)_32rem]'
            : 'grid gap-8 print:block lg:grid-cols-[minmax(0,1fr)_12rem] 2xl:grid-cols-[minmax(0,1fr)_16rem]'
        }
      >
        <div className="min-w-0">
          {page.content_md.trim() === '' ? (
            <p className="text-sm text-muted-foreground">{t('wiki.page.empty')}</p>
          ) : (
            <MarkdownContent
              spaceId={space.id}
              markdown={page.content_md}
              lookup={titles}
              onCreateMissing={abilities.create ? (title) => createPage({ title }) : undefined}
            />
          )}
        </div>
        {discussing ? (
          <Suspense fallback={<LoadingState rows={3} />}>
            <PageDiscussion
              page={page}
              space={space}
              thread={search.thread}
              highlight={search.message}
              onClose={() => setDiscussing(false)}
            />
          </Suspense>
        ) : (
          <aside className="hidden lg:block print:hidden">
            <div className="sticky top-4">
              <TableOfContents headings={headings} />
            </div>
          </aside>
        )}
      </div>
      <div className="print:hidden">
        <PageTickets page={page} editable={abilities.edit} />
        <DriveLinks
          target={pageTarget(page.id, space.id)}
          role={space.my_role}
          editable={abilities.edit}
        />
        <Attachments page={page} />
      </div>
    </article>
  )
}

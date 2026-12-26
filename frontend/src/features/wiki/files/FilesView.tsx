import { Link } from '@tanstack/react-router'
import { Upload } from 'lucide-react'
import { useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { AiLockBadge } from '@/features/ai/policy/AiLockBadge'
import { FilteredEmpty } from '@/features/shared/FilteredEmpty'
import { When } from '@/features/shared/When'
import { EmptyState, ErrorState, LoadingState, LoadMore } from '@/features/shared/states'
import { formatBytes } from '@/lib/format'
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { PageOptions } from '../PageParentSelect'
import { buildTree, flattenTree, isMemory } from '../tree'
import { useWiki } from '../WikiContext'
import { DropStatus } from './DropStatus'
import { useDrop } from './dropping'
import { useSpaceFiles } from './queries'

/** The files of all the space's pages in one list, each with its page; new ones are
 *  put here: on a page one chooses, else on the space's page for files. */
export function FilesView() {
  const { t, i18n } = useTranslation()
  const { space, abilities, nodes } = useWiki()
  const [text, setText] = useState('')
  const q = useDebouncedValue(text.trim())
  const files = useSpaceFiles(space.id, q)
  const { drop, start, stop, dismiss } = useDrop(space.id)
  const running = drop?.running === true
  const dropButton = useRef<HTMLButtonElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const pages = useMemo(
    () => flattenTree(buildTree(nodes)).filter(({ node }) => !isMemory(node)),
    [nodes],
  )
  const [pageId, setPageId] = useState('')
  const page = nodes.find((node) => node.id === pageId)
  return (
    <section aria-labelledby="files-heading">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1 basis-72">
          <h2 id="files-heading" className="text-base font-semibold">
            {t('wiki.files.title')}
          </h2>
          <p className="mt-1 max-w-prose text-sm text-muted-foreground">
            {t('wiki.files.description')}
          </p>
        </div>
        {abilities.create && (
          <div className="flex min-w-0 flex-wrap items-end gap-2">
            <div className="flex min-w-0 flex-col gap-1">
              <Label htmlFor="files-page">{t('wiki.files.page')}</Label>
              <NativeSelect
                id="files-page"
                className="max-w-64"
                value={page ? page.id : ''}
                disabled={running}
                onChange={(event) => setPageId(event.target.value)}
              >
                <option value="">{t('wiki.files.loosePage')}</option>
                <PageOptions options={pages} />
              </NativeSelect>
            </div>
            <input
              ref={input}
              type="file"
              multiple
              className="sr-only"
              tabIndex={-1}
              aria-label={t('wiki.files.drop')}
              onChange={(event) => {
                const chosen = [...(event.target.files ?? [])]
                if (chosen.length > 0)
                  start(chosen, page && { page_id: page.id, title: page.title })
                event.target.value = ''
              }}
            />
            <Button ref={dropButton} disabled={running} onClick={() => input.current?.click()}>
              <Upload aria-hidden />
              {running ? t('wiki.files.dropping') : t('wiki.files.drop')}
            </Button>
          </div>
        )}
      </div>
      {drop && <DropStatus drop={drop} onStop={stop} onDismiss={dismiss} dropButton={dropButton} />}
      <Input
        type="search"
        className="mb-4 max-w-sm"
        value={text}
        maxLength={100}
        onChange={(event) => setText(event.target.value)}
        aria-label={t('wiki.files.search')}
        placeholder={t('wiki.files.search')}
      />
      {files.isPending ? (
        <LoadingState />
      ) : files.isError ? (
        <ErrorState error={files.error} onRetry={() => void files.refetch()} />
      ) : files.items.length === 0 ? (
        q ? (
          <FilteredEmpty text={t('wiki.files.noMatch')} onReset={() => setText('')} />
        ) : (
          <EmptyState text={t('wiki.files.empty')} />
        )
      ) : (
        <ul className="flex flex-col divide-y rounded-lg border">
          {files.items.map((file) => (
            <li key={file.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 px-3 py-2">
              <div className="min-w-0 basis-full text-sm sm:flex-1 sm:basis-0">
                <a
                  href={file.url}
                  download
                  className="block truncate font-medium underline-offset-4 hover:underline"
                >
                  {file.filename}
                </a>
                <p className="truncate text-xs text-muted-foreground">
                  {t('wiki.files.onPage')}{' '}
                  <Link
                    to="/go/page/$pageId"
                    params={{ pageId: file.page_id }}
                    search={{ file: true }}
                    className="underline underline-offset-4 hover:text-foreground"
                  >
                    {file.page_title}
                  </Link>
                </p>
              </div>
              {file.no_ai && <AiLockBadge moderates={abilities.moderate} />}
              <span className="text-xs text-muted-foreground">
                {formatBytes(file.size, i18n.language)} · <When at={file.created_at} />
              </span>
            </li>
          ))}
        </ul>
      )}
      <LoadMore
        hasMore={files.hasMore}
        loading={files.loadingMore}
        error={files.moreError}
        onLoad={files.loadMore}
      />
    </section>
  )
}

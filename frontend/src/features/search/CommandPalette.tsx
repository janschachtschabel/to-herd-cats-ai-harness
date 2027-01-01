// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/search/CommandPalette.tsx
import { useNavigate, useParams } from '@tanstack/react-router'
import { HardDrive, Search } from 'lucide-react'
import { useId, useRef, useState, type KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { useOffersDriveSearch } from '@/features/drive/search/offer'
import { messageTarget, useOpenMessage } from '@/features/messaging/targets'
import { useRecent } from '@/features/quick/queries'
import { useOpenTarget } from '@/features/quick/target'
import { ErrorState } from '@/features/shared/states'
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { PaletteList } from './PaletteList'
import { isHit, type PaletteItem, useSearch } from './queries'

/** Search over every page, converted file, message and ticket one may read: Up/Down
 *  choose, Enter opens, Escape closes; a ticket's key (`HC-42`) finds that ticket
 *  first; while nothing is typed, what one opened last is offered. Inside a space, "only this space" narrows the search to it (its pages, files,
 *  channels, page discussions and tickets); "files only" to converted files, whose hit
 *  opens the file's page. A further page that fails leaves the hits that are shown and
 *  offers to search again (review M5 RA12-1). */
export function CommandPalette({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const openMessage = useOpenMessage()
  const currentSpace = useParams({ strict: false, select: (p) => p.spaceId ?? null })
  const [text, setText] = useState('')
  const [onlyHere, setOnlyHere] = useState(false)
  const [onlyFiles, setOnlyFiles] = useState(false)
  const [active, setActive] = useState(0)
  const q = useDebouncedValue(text.trim(), 250)
  // Until the typed text is searched for, the hits below are another text's: the keys
  // leave them alone (audit 5, AU5-3).
  const settled = q === text.trim()
  const spaceId = onlyHere ? currentSpace : null
  const results = useSearch(q, spaceId, onlyFiles)
  const recent = useRecent()
  const openTarget = useOpenTarget()
  const idle = q === ''
  const offered: PaletteItem[] = !idle
    ? results.items
    : onlyFiles
      ? []
      : recent.items.filter((one) => !spaceId || one.space_id === spaceId)
  const offersDrive = useOffersDriveSearch()
  const listId = useId()
  const input = useRef<HTMLInputElement>(null)
  const optionId = (i: number) => `${listId}-${i}`

  function openOne(hit: PaletteItem) {
    onOpenChange(false)
    if (!isHit(hit)) return openTarget(hit)
    if (hit.type === 'message') {
      openMessage(messageTarget(hit.conversation, hit.id, hit.parent_id))
      return
    }
    if (hit.type === 'file') {
      void navigate({
        to: '/go/page/$pageId',
        params: { pageId: hit.page_id },
        search: { file: true },
      })
      return
    }
    if (hit.type === 'ticket') {
      void navigate({ to: '/tickets/$number', params: { number: String(hit.number) } })
      return
    }
    void navigate({
      to: '/spaces/$spaceId/p/$',
      params: { spaceId: hit.space_id, _splat: hit.path },
    })
  }

  /** The focus stays in the field, so the list has to be scrolled to the hit. */
  function choose(index: number) {
    setActive(index)
    document.getElementById(optionId(index))?.scrollIntoView({ block: 'nearest' })
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    const count = settled ? offered.length : 0
    if (event.key === 'ArrowDown' && count) choose((active + 1) % count)
    else if (event.key === 'ArrowUp' && count) choose((active - 1 + count) % count)
    else if (event.key === 'Enter' && settled && offered[active]) openOne(offered[active])
    else return
    event.preventDefault()
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="top-[15%] translate-y-0 gap-0 p-0 sm:max-w-xl">
        <DialogTitle className="sr-only">{t('search.title')}</DialogTitle>
        <DialogDescription className="sr-only">{t('search.description')}</DialogDescription>
        {/* `pr-12`: the dialog's close button stands there, outside the field. */}
        <div className="focus-bar flex items-center gap-2 border-b-2 pr-12 pl-3">
          <Search aria-hidden className="size-4 text-muted-foreground" />
          <input
            ref={input}
            role="combobox"
            aria-expanded={offered.length > 0}
            aria-controls={listId}
            aria-activedescendant={offered.length ? optionId(active) : undefined}
            aria-autocomplete="list"
            aria-label={t('search.input')}
            placeholder={t('search.placeholder')}
            className="focus-bar-field h-12 min-w-0 flex-1 bg-transparent px-2 text-sm"
            value={text}
            onChange={(event) => {
              setText(event.target.value)
              setActive(0)
            }}
            onKeyDown={onKeyDown}
            autoFocus
          />
        </div>
        <div className="flex flex-wrap gap-x-4 border-b px-3 py-2 text-xs text-muted-foreground">
          {currentSpace && (
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="accent-primary"
                checked={onlyHere}
                onChange={(event) => {
                  setOnlyHere(event.target.checked)
                  setActive(0)
                }}
              />
              {t('search.onlyHere')}
            </label>
          )}
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              className="accent-primary"
              checked={onlyFiles}
              onChange={(event) => {
                setOnlyFiles(event.target.checked)
                setActive(0)
              }}
            />
            {t('search.onlyFiles')}
          </label>
        </div>
        <div className="max-h-[60vh] overflow-y-auto p-2">
          {idle && offered.length > 0 && (
            <p aria-hidden className="px-3 py-1 text-xs text-muted-foreground">
              {t('quick.recent')}
            </p>
          )}
          {results.isError && results.items.length === 0 ? (
            <ErrorState error={results.error} />
          ) : idle && offered.length === 0 ? (
            <p className="p-3 text-sm text-muted-foreground">{t('search.hint')}</p>
          ) : offered.length === 0 ? (
            <p className="p-3 text-sm text-muted-foreground" role="status">
              {results.isFetching ? t('states.loading') : t('search.empty')}
            </p>
          ) : (
            <PaletteList
              id={listId}
              label={idle ? t('quick.recent') : t('search.results')}
              items={offered}
              active={active}
              optionId={optionId}
              onActive={setActive}
              onOpen={openOne}
            />
          )}
          {results.isError && results.items.length > 0 && (
            <div className="flex flex-col gap-2 p-2">
              <ErrorState error={results.error} />
              <Button
                variant="outline"
                size="sm"
                className="self-center"
                onClick={() => {
                  setActive(0)
                  results.restart()
                  input.current?.focus() // this button goes with the list
                }}
              >
                {t('search.again')}
              </Button>
            </div>
          )}
          {!idle && offersDrive && (
            <div className="border-t p-2">
              <Button
                variant="ghost"
                size="sm"
                className="w-full justify-start"
                onClick={() => {
                  onOpenChange(false)
                  void navigate({ to: '/drive/search', search: { q } })
                }}
              >
                <HardDrive aria-hidden />
                {t('drive.search.inPalette', { q })}
              </Button>
            </div>
          )}
          {results.hasMore && !results.expired && (
            <div className="flex justify-center p-2">
              <Button variant="outline" size="sm" onClick={results.loadMore}>
                {t('actions.loadMore')}
              </Button>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}

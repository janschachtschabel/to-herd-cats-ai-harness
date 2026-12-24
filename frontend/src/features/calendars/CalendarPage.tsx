import { Link } from '@tanstack/react-router'
import { Plus } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { ErrorState, LoadingState, PageHeader } from '@/features/shared/states'
import { errorMessage } from '@/lib/errors'
import { useDebouncedValue } from '@/lib/useDebouncedValue'
import { CalendarList, type CalendarGroup } from './CalendarList'
import { PageFocus, useReturnFocus } from './focus'
import { rangeOf, shiftAnchor, todayIn, windowOf, type Day } from './dates'
import { periodTitle } from './display'
import { CalendarActions } from './manage/CalendarActions'
import { EventDialog } from './event/EventDialog'
import { EventView } from './event/EventView'
import { OverlaySwitches } from './overlays/OverlaySwitches'
import { useCalendarOverlays } from './overlays/useCalendarOverlays'
import { useCalendarSources } from './sources'
import { useWindow, windowQuery } from './queries'
import type { CalendarSearch } from './search'
import { Toolbar } from './Toolbar'
import { AgendaView } from './views/AgendaView'
import { DayView } from './views/DayView'
import { MonthView } from './views/MonthView'
import { WeekView } from './views/WeekView'
import { useHiddenCalendars } from './visibility'
import { useLinkedSubscription } from './linked'
import { useOpening } from './opening'
import { ProposalStrip } from './proposals/ProposalStrip'
import { SubscriptionDialog } from './subscriptions/SubscriptionDialog'
import { useCalendarZone } from './zone'
import { ZoneNote } from './ZoneNote'

/** The calendar (`/calendar`, plan M10 decision 17): the calendars of one's spaces, or
 *  with `space` one space's (the named way, audited for an admin outside it), in four
 *  views; view and day stand in the address. The server expands the series, judges
 *  sight and redacts; this page only shows what the window gives. */
export function CalendarPage({
  search,
  onSearch,
}: {
  search: CalendarSearch
  onSearch: (next: CalendarSearch, options?: { replace?: boolean }) => void
}) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language
  const zone = useCalendarZone()
  const today = todayIn(zone)
  const view = search.view ?? 'month'
  const anchor = search.date ?? today
  const range = useMemo(() => rangeOf(view, anchor, locale), [view, anchor, locale])
  const sources = useCalendarSources(search.space)
  const { hidden, toggle } = useHiddenCalendars()
  const [query, setQuery] = useState('')
  const q = useDebouncedValue(query.trim(), 300)
  const [creating, setCreating] = useState(false)
  // The focus after a dialog closes and after a day opens (M10a-C-2, M10a-C-6).
  const heading = useRef<HTMLHeadingElement>(null)
  const eventFocus = useReturnFocus(heading)
  const createFocus = useReturnFocus(heading)
  const focusHeading = useRef(false)
  const [subscribed, setSubscribed] = useState<CalendarGroup['calendars'][number] | null>(null)

  const listed = sources.calendars.items
  // Where a new event may go: calendars of spaces where `my_role` gives calendar.write.
  const writable = useMemo(
    () =>
      sources.groups
        .flatMap((group) => group.calendars)
        .filter((calendar) => calendar.abilities?.write)
        .map((calendar) => ({ id: calendar.id, label: calendar.label })),
    [sources.groups],
  )
  // Hidden calendars are left out of what loaded: hiding asks nothing again, and the
  // window keeps what one sees in calendars the list does not hold.
  const params = {
    ...windowOf(range, zone),
    timeZone: zone,
    spaceId: search.space,
    q: q || undefined,
  }
  const events = useWindow(params, { everything: view !== 'agenda' })
  const occurrences = useMemo(
    () => events.items.filter((o) => !hidden.has(o.calendar_id)),
    [events.items, hidden],
  )

  const go = (next: Partial<CalendarSearch>) => onSearch({ ...search, ...next })
  // Opened from the address (the activity's „Öffnen“, M10a-C-8), then taken out of it.
  const leave = useCallback(
    (keys: Partial<CalendarSearch>) => onSearch({ ...search, ...keys }, { replace: true }),
    [search, onSearch],
  )
  const { opened, openEvent, close, found, window, answered } = useOpening({
    search,
    events,
    windowKey: windowQuery(params).queryKey,
    zone,
    agenda: view === 'agenda',
    remember: eventFocus.remember,
    leave,
  })
  useLinkedSubscription({
    calendarId: search.subscription,
    groups: sources.groups,
    known: !sources.calendars.isPending && !sources.spaces.isPending,
    onOpen: setSubscribed,
    onDone: useCallback(() => leave({ subscription: undefined }), [leave]),
  })
  // The day replaces what opened it (a month's cell, a week's day): the focus goes to
  // its heading, never back to the top of the document.
  const openDay = (day: Day) => {
    focusHeading.current = true
    go({ view: 'day', date: day })
  }
  useEffect(() => {
    if (!focusHeading.current) return
    focusHeading.current = false
    heading.current?.focus()
  }, [view, anchor])
  const overlays = useCalendarOverlays({ range, zone, spaceId: search.space })
  const shared = {
    occurrences,
    calendars: sources.infos,
    zone,
    today,
    onOpen: openEvent,
    // A title search shows what matches it alone.
    overlays: q ? undefined : overlays.days,
  }
  const allHidden = listed.length > 0 && listed.every((c) => hidden.has(c.id))
  // Only a window that answered for what is shown may say it is empty (`answered`),
  // nor while overlays are listed (R12a-6).
  const empty = answered && !events.hasMore && occurrences.length === 0 && !shared.overlays?.size

  return (
    <PageFocus.Provider value={heading}>
      <div>
        <PageHeader
          title={
            sources.namedSpace
              ? t('calendar.named', { space: sources.namedSpace.name })
              : t('calendar.title')
          }
          actions={
            <>
              <CalendarActions
                spaces={sources.moderated}
                zone={zone}
                linked={sources.hasExternal}
              />
              {writable.length > 0 && (
                <Button
                  type="button"
                  onClick={() => {
                    createFocus.remember()
                    setCreating(true)
                  }}
                >
                  <Plus aria-hidden />
                  {t('calendar.create')}
                </Button>
              )}
            </>
          }
        >
          <ZoneNote zone={zone} />
          {search.space && (
            <Link
              to="/calendar"
              search={{ view: search.view, date: search.date }}
              className="text-sm underline"
            >
              {t('calendar.showAll')}
            </Link>
          )}
        </PageHeader>
        <div className="flex flex-col gap-6 lg:flex-row">
          <aside className="lg:w-56 lg:shrink-0">
            {sources.calendars.isPending || sources.spaces.isPending ? (
              <LoadingState rows={3} />
            ) : sources.calendars.isError && !sources.calendars.moreError ? (
              <ErrorState error={sources.calendars.error} onRetry={sources.calendars.refetch} />
            ) : (
              <div className="flex flex-col gap-3">
                {sources.spaces.isError && (
                  <ErrorState error={sources.spaces.error} onRetry={sources.spaces.refetch} />
                )}
                <CalendarList groups={sources.groups} hidden={hidden} onToggle={toggle} />
                {sources.calendars.moreError && (
                  <ErrorState
                    error={sources.calendars.moreError}
                    onRetry={sources.calendars.loadMore}
                  />
                )}
              </div>
            )}
            <div className="mt-4 flex flex-col gap-2">
              <OverlaySwitches
                kinds={overlays.kinds}
                hidden={overlays.hidden}
                onToggle={overlays.toggle}
              />
              {overlays.error && (
                <p role="alert" className="text-sm text-destructive">
                  {t('calendar.overlays.failed')} {errorMessage(t, overlays.error)}{' '}
                  <button type="button" className="underline" onClick={overlays.refetch}>
                    {t('actions.retry')}
                  </button>
                </p>
              )}
            </div>
          </aside>
          <div className="min-w-0 flex-1">
            <Toolbar
              view={view}
              title={periodTitle(view, anchor, range, locale)}
              headingRef={heading}
              query={query}
              onToday={() => go({ date: undefined })}
              onStep={(step) => go({ date: shiftAnchor(view, anchor, step) })}
              onView={(next) => go({ view: next })}
              onQuery={setQuery}
            />
            <div className="mb-2 min-h-5 text-sm text-muted-foreground" role="status">
              {allHidden
                ? t('calendar.window.hidden')
                : events.isPlaceholder
                  ? t('states.loading')
                  : !events.isError && (events.loadingMore || (events.hasMore && view !== 'agenda'))
                    ? t('calendar.window.loadingMore')
                    : empty
                      ? t('calendar.window.empty')
                      : null}
            </div>
            <ProposalStrip range={windowOf(range, zone)} zone={zone} calendars={sources.infos} />
            {events.isError && (
              <div className="mb-3">
                <ErrorState
                  error={events.error}
                  onRetry={events.moreError ? events.loadMore : events.refetch}
                />
              </div>
            )}
            {events.isPending ? (
              <LoadingState />
            ) : (
              // Kept while the next window loads (its last answer stays): the grid keeps
              // the keyboard's focus when a step turns the month.
              // `relative`: its screen-reader texts scroll with it, not with the page.
              <div
                className="relative overflow-x-auto"
                aria-busy={events.isPlaceholder || undefined}
              >
                {view === 'month' && (
                  <MonthView
                    {...shared}
                    anchor={anchor}
                    onOpenDay={openDay}
                    onAnchor={(day) => go({ date: day })}
                  />
                )}
                {view === 'week' && <WeekView {...shared} anchor={anchor} onOpenDay={openDay} />}
                {view === 'day' && <DayView {...shared} anchor={anchor} />}
                {view === 'agenda' && (
                  <AgendaView
                    {...shared}
                    first={range.first}
                    last={range.last}
                    hasMore={events.hasMore && !events.isError}
                    loadingMore={events.loadingMore}
                    onLoadMore={events.loadMore}
                  />
                )}
              </div>
            )}
          </div>
        </div>
        <EventView
          occurrence={opened?.occurrence ?? null}
          found={found}
          whole={opened?.whole}
          window={window}
          calendar={opened ? sources.infos.get(opened.occurrence.calendar_id) : undefined}
          zone={zone}
          onClose={close}
          onCloseAutoFocus={eventFocus.onCloseAutoFocus}
        />
        <EventDialog
          open={creating}
          onOpenChange={setCreating}
          calendars={writable}
          day={anchor}
          zone={zone}
          onCloseAutoFocus={createFocus.onCloseAutoFocus}
        />
        {subscribed && (
          <SubscriptionDialog
            calendarId={subscribed.id}
            spaceId={subscribed.source.space_id}
            label={subscribed.label}
            open
            onOpenChange={(open) => !open && setSubscribed(null)}
          />
        )}
      </div>
    </PageFocus.Provider>
  )
}

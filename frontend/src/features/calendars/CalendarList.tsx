import { Link as RouterLink } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { TONE_DOT, type CalendarInfo } from './display'
import { CalendarMenu } from './manage/CalendarMenu'
import type { Account, Link } from './accounts/queries'
import { stateOf } from './accounts/state'
import type { Calendar } from './queries'

export interface CalendarGroup {
  spaceId: string
  spaceName: string
  /** `source`: the calendar as the API gave it (kind, default, version); `link`: my
   *  own link of an external calendar (task 17), when it is mine, and `account` the
   *  account it belongs to. */
  calendars: (CalendarInfo & {
    id: string
    source: Calendar
    link?: Link | undefined
    account?: Account | undefined
  })[]
}

/** The calendars by space, each with a switch to show or hide it; a calendar one may
 *  only read says so (from `my_role`, never a role name in the UI). */
export function CalendarList({
  groups,
  hidden,
  onToggle,
}: {
  groups: CalendarGroup[]
  hidden: ReadonlySet<string>
  onToggle: (calendarId: string) => void
}) {
  const { t } = useTranslation()
  return (
    <section aria-labelledby="calendar-list-heading" className="flex flex-col gap-3">
      <h2 id="calendar-list-heading" className="text-sm font-semibold">
        {t('calendar.list.title')}
      </h2>
      {groups.length === 0 && (
        <p className="text-sm text-muted-foreground">{t('calendar.list.empty')}</p>
      )}
      {groups.map((group) => (
        <fieldset key={group.spaceId} className="flex min-w-0 flex-col gap-1">
          <legend className="mb-1 truncate text-xs font-medium text-muted-foreground">
            {group.spaceName}
          </legend>
          {group.calendars.map((calendar) => (
            <div key={calendar.id} className="flex min-w-0 items-center gap-1">
              <label className="flex min-w-0 flex-1 cursor-pointer items-center gap-2 rounded-md px-1 py-0.5 text-sm hover:bg-muted">
                <input
                  type="checkbox"
                  className="size-4 shrink-0 accent-primary"
                  checked={!hidden.has(calendar.id)}
                  onChange={() => onToggle(calendar.id)}
                />
                <span
                  aria-hidden
                  className={cn('size-2.5 shrink-0 rounded-full', TONE_DOT[calendar.color])}
                />
                <span className="min-w-0 flex-1 truncate">{calendar.label}</span>{' '}
                <ReadOnlyMark calendar={calendar} />
              </label>
              <SyncMark calendar={calendar} />
              <CalendarMenu calendar={calendar} />
            </div>
          ))}
        </fieldset>
      ))}
    </section>
  )
}

/** A subscription says so, and so does my linked calendar written in both
 *  directions; any other calendar one cannot write into is „nur lesen“. */
function ReadOnlyMark({ calendar }: { calendar: CalendarGroup['calendars'][number] }) {
  const { t } = useTranslation()
  const writable = calendar.abilities ? calendar.abilities.write : calendar.source.kind === 'local'
  const text =
    calendar.source.kind === 'subscription'
      ? t('calendar.list.subscription')
      : calendar.link && writable
        ? t('calendar.list.linked')
        : !writable
          ? t('calendar.list.readOnly')
          : null
  return text && <span className="shrink-0 text-xs text-muted-foreground">{text}</span>
}

type SyncSign = 'paused' | 'failing' | 'reconnect' | 'too_large' | 'gone'

/** Why my linked calendar is not being synced, if it is not (M10b-C-9, A-5): too large
 *  or gone at its provider (read-only here), or its account paused, failing or to be
 *  connected again (new events wait here until it syncs again). */
export function syncSign(link: Link | undefined, account: Account | undefined): SyncSign | null {
  if (!link) return null
  if (link.state === 'too_large' || link.state === 'gone') return link.state
  if (!account) return null
  const state = stateOf(account)
  if (state === 'paused' || state === 'paused_by_me') return 'paused'
  if (state === 'failing') return 'failing'
  if (state === 'consent' || state === 'reconnect') return 'reconnect'
  return null
}

/** The sign as a link to the accounts page, where it is dealt with; its name starts
 *  with the visible word (WCAG 2.5.3). */
function SyncMark({ calendar }: { calendar: CalendarGroup['calendars'][number] }) {
  const { t } = useTranslation()
  const sign = syncSign(calendar.link, calendar.account)
  if (!sign) return null
  const word = t(`calendar.list.sync.${sign}`)
  return (
    <RouterLink
      to="/calendar/accounts"
      aria-label={t('calendar.list.sync.open', { state: word, calendar: calendar.label })}
      className="shrink-0 rounded-sm px-1 text-xs font-medium text-amber-800 underline-offset-2 hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none dark:text-amber-300"
    >
      {word}
    </RouterLink>
  )
}

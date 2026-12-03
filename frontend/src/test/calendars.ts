import type { Schemas } from '@/lib/api'
import { calendarAbilities } from '@/features/calendars/abilities'
import type { CalendarInfo } from '@/features/calendars/display'

type Calendar = Schemas['CalendarOut']
type Occurrence = Schemas['OccurrenceOut']
type Event = Schemas['EventOut']
type Attendee = Schemas['AttendeeOut']
type Subscription = Schemas['SubscriptionOut']
type Feed = Schemas['FeedOut']

let counter = 0
const nextId = () => `00000000-0000-4000-8000-${String(++counter).padStart(12, '0')}`

export function makeCalendar(overrides: Partial<Calendar> = {}): Calendar {
  return {
    id: nextId(),
    space_id: nextId(),
    name: 'Team',
    color: 'blue',
    is_default: false,
    kind: 'local',
    time_zone: 'Europe/Berlin',
    version: 1,
    ...overrides,
  }
}

export function makeOccurrence(overrides: Partial<Occurrence> = {}): Occurrence {
  return {
    event_id: nextId(),
    calendar_id: 'cal-1',
    space_id: 'space-1',
    series_id: null,
    start: '2026-11-19T09:00:00Z',
    end: '2026-11-19T10:00:00Z',
    all_day: false,
    recurring: false,
    recurrence_id: null,
    title: 'Teamrunde',
    location: null,
    status: 'confirmed',
    visibility: 'default',
    busy: true,
    redacted: false,
    ...overrides,
  }
}

/** The views' calendar lookup: `cal-1` „Team“ (blue, editor). */
export function calendarInfos(): Map<string, CalendarInfo> {
  return new Map([
    ['cal-1', { label: 'Team', color: 'blue', abilities: calendarAbilities('editor') }],
  ])
}

/** A stored event as `GET /api/events/{id}` shows it in full: a single one, Thursday
 *  19 November 2026, 10:00–11:00 in Berlin. */
export function makeEvent(overrides: Partial<Event> = {}): Event {
  return {
    id: nextId(),
    calendar_id: 'cal-1',
    space_id: 'space-1',
    series_id: null,
    recurrence_id: null,
    uid: 'uid-1',
    title: 'Teamrunde',
    description: '',
    location: '',
    all_day: false,
    starts_at: '2026-11-19T09:00:00Z',
    ends_at: '2026-11-19T10:00:00Z',
    first_day: null,
    last_day: null,
    time_zone: 'Europe/Berlin',
    rrule: null,
    rdates: [],
    exdates: [],
    recurs_until: null,
    status: 'confirmed',
    visibility: 'default',
    busy: true,
    organizer: { type: 'user', id: 'user-organiser' },
    organizer_email: null,
    created_by_run_id: null,
    redacted: false,
    version: 1,
    ...overrides,
  }
}

/** An attendee row: a person of the system who has not answered yet. */
export function makeAttendee(overrides: Partial<Attendee> = {}): Attendee {
  return {
    id: nextId(),
    type: 'user',
    principal_id: nextId(),
    email: null,
    name: 'Lea Löwe',
    role: 'required',
    response: 'needs_action',
    delivery: 'internal',
    ...overrides,
  }
}

/** A calendar subscription that works: fetched once, due again in the future. */
export function makeSubscription(overrides: Partial<Subscription> = {}): Subscription {
  return {
    id: nextId(),
    calendar_id: 'cal-1',
    space_id: 'space-team',
    host: 'feiertage.example',
    fetched_at: '2026-11-18T08:00:00Z',
    next_fetch_at: '2030-01-01T00:00:00Z',
    failures: 0,
    last_code: null,
    paused_at: null,
    version: 1,
    ...overrides,
  }
}

/** One of my feeds: „Meine Termine“ in full, never fetched. */
export function makeFeed(overrides: Partial<Feed> = {}): Feed {
  return {
    id: nextId(),
    calendar_id: null,
    busy_only: false,
    created_at: '2026-11-18T08:00:00Z',
    last_used_at: null,
    revoked_at: null,
    ...overrides,
  }
}

/** The query keys of calendars. Every key starts with `calendars`: a `resync` refreshes
 *  them all, a `calendar.changed` (ids only) what it can change (`live.ts`). */
export const calendarKeys = {
  all: ['calendars'] as const,
  /** The calendars of the spaces one belongs to (`GET /api/calendars`). */
  calendars: ['calendars', 'list'] as const,
  /** One space's calendars, the named way (`GET /api/spaces/{id}/calendars`). */
  spaces: ['calendars', 'space'] as const,
  space: (spaceId: string) => ['calendars', 'space', spaceId] as const,
  /** The spaces the calendars belong to: their names, kinds and one's roles. */
  spaceNames: ['calendars', 'space-names'] as const,
  /** The window's occurrences, keyed by what is asked. */
  windows: ['calendars', 'window'] as const,
  window: (params: object) => ['calendars', 'window', params] as const,
  /** Ticket due days, sprints and automation terms beside the events (task 12a). */
  overlays: ['calendars', 'overlays'] as const,
  overlay: (params: object) => ['calendars', 'overlays', params] as const,
  /** A space's subscriptions (task 12b; `calendar.moderate`). */
  subscriptions: (spaceId: string) => ['calendars', 'subscriptions', spaceId] as const,
  /** One's own feeds (task 12b). */
  feeds: ['calendars', 'feeds'] as const,
  /** One's accounts at calendar providers and each one's links (task 17). */
  accounts: ['calendars', 'accounts'] as const,
  links: (accountId: string) => ['calendars', 'accounts', accountId, 'links'] as const,
  /** The local versions kept for one (task 17). */
  conflicts: ['calendars', 'conflicts'] as const,
  /** The calendar apps a Google account connects through (task 17). */
  apps: ['calendars', 'apps'] as const,
  /** One's open event proposals from agents' runs (task 19), keyed by the range asked. */
  proposals: ['calendars', 'proposals'] as const,
  proposalRange: (params: object) => ['calendars', 'proposals', params] as const,
  /** One event (Task 11 shows it). */
  events: ['calendars', 'event'] as const,
  event: (eventId: string) => ['calendars', 'event', eventId] as const,
}

/** The roots of calendar questions that are counted or ask a provider: kept outside
 *  `calendars`, and never asked again by a live refresh, `access.changed` included
 *  (review G4-6). */
export const REMOTE_ROOT = 'calendar-remote'
export const DRY_RUN_ROOT = 'calendar-dry-run'
export const FREEBUSY_ROOT = 'calendar-freebusy'
export const FREE_SLOTS_ROOT = 'calendar-free-slots'
export const COUNTED_CALENDAR_ROOTS = [REMOTE_ROOT, DRY_RUN_ROOT, FREEBUSY_ROOT, FREE_SLOTS_ROOT]

/** An account's calendars at its provider (task 17): asking them asks the provider and
 *  counts against 30 asks in 10 minutes, so the key lies outside `calendars` and no
 *  refresh asks it again; the picker asks anew each time it opens. */
export const remoteKey = (accountId: string) => [REMOTE_ROOT, accountId] as const

/** What a change would drop (`dry_run`, plan M10 task 11): a counted write, so the key
 *  lies outside `calendars` and no refresh asks it again. */
export const dryRunKey = (eventId: string, request: unknown) =>
  [DRY_RUN_ROOT, eventId, request] as const

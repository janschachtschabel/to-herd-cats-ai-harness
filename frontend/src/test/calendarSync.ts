import type { Schemas } from '@/lib/api'

type Account = Schemas['AccountOut']
type Link = Schemas['LinkOut']
type Remote = Schemas['RemoteCalendarOut']
type Conflict = Schemas['ConflictOut']
type App = Schemas['ClientOut']
type Overview = Schemas['AccountOverviewOut']

let counter = 0
const nextId = () => `00000000-0000-4000-9000-${String(++counter).padStart(12, '0')}`

/** A CalDAV account that syncs, due again in the future. */
export function makeAccount(overrides: Partial<Account> = {}): Account {
  return {
    id: nextId(),
    provider: 'caldav',
    state: 'active',
    origins: ['https://dav.example.com'],
    failures: 0,
    last_code: null,
    next_sync_at: '2030-01-01T08:00:00Z',
    copy_link_id: null,
    app_name: null,
    version: 1,
    ...overrides,
  }
}

/** A two-way link that is fine. */
export function makeLink(overrides: Partial<Link> = {}): Link {
  return {
    id: nextId(),
    account_id: 'acc-1',
    calendar_id: 'cal-ext',
    remote_id: 'work',
    mode: 'two_way',
    state: 'ok',
    held_back: 0,
    version: 1,
    ...overrides,
  }
}

/** A remote calendar the provider lets be written, not linked yet. */
export function makeRemote(overrides: Partial<Remote> = {}): Remote {
  return {
    remote_id: 'work',
    name: 'Arbeit',
    writable: true,
    time_zone: 'Europe/Berlin',
    link_id: null,
    ...overrides,
  }
}

/** A kept local version of a single timed event. */
export function makeConflict(overrides: Partial<Conflict> = {}): Conflict {
  return {
    id: nextId(),
    account_id: 'acc-1',
    event_id: 'event-1',
    remote_deleted: false,
    created_at: '2026-11-20T09:30:00Z',
    kept: {
      uid: 'uid-1',
      event: {
        at: '2026-11-24T09:00:00+00:00',
        seconds: 3600,
        status: 'confirmed',
        busy: true,
        title: 'Budgetrunde',
        location: 'Raum 4',
        description: 'Zahlen mitbringen',
        visibility: 'default',
        addresses: ['gast@example.com'],
      },
      overrides: {},
    },
    ...overrides,
  }
}

/** A Google calendar app as the administration sees it. */
export function makeApp(overrides: Partial<App> = {}): App {
  return {
    id: nextId(),
    name: 'Google',
    authorization_endpoint: 'https://accounts.google.com/o/oauth2/v2/auth',
    token_endpoint: 'https://oauth2.googleapis.com/token',
    revocation_endpoint: 'https://oauth2.googleapis.com/revoke',
    client_id: '1234-abc.apps.googleusercontent.com',
    has_client_secret: true,
    client_secret_kind: 'enc',
    token_auth: 'client_secret_post',
    scopes: 'https://www.googleapis.com/auth/calendar.events',
    resource: null,
    issuer: 'https://accounts.google.com',
    issuer_in_response: false,
    callback_url: 'https://herd.example.com/api/ai/oauth/app-1/callback',
    version: 1,
    created_at: '2026-11-20T09:30:00Z',
    updated_at: '2026-11-20T09:30:00Z',
    ...overrides,
  }
}

/** An account in the administration's overview. */
export function makeOverview(overrides: Partial<Overview> = {}): Overview {
  return {
    id: nextId(),
    user_id: nextId(),
    user_name: 'Lea Löwe',
    provider: 'google',
    state: 'active',
    failures: 0,
    last_code: null,
    next_sync_at: '2030-01-01T08:00:00Z',
    links: 2,
    conflicts: 0,
    version: 1,
    ...overrides,
  }
}

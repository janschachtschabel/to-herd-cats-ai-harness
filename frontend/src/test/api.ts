import { vi } from 'vitest'
import type {
  Attachment,
  DirectoryEntry,
  Me,
  Page,
  Permission,
  Space,
  Tag,
  TreeNode,
  User,
  VersionSummary,
  WikiPage,
} from '@/lib/api'

export interface Call {
  method: string
  path: string
  query: URLSearchParams
  body: unknown
  headers: Headers
}

export interface Reply {
  status?: number
  body?: unknown
  headers?: Record<string, string>
}

type Handler = (call: Call, params: Record<string, string>) => unknown

/** Answers every test gets unless it names its own: an installed system (the sign-in
 *  page asks whether the setup wizard is open, plan Einrichtungsassistent). */
const DEFAULTS: Record<string, Handler | object> = {
  'GET /api/setup/status': { open: false },
}

/**
 * Answers the app's fetches from `routes`, keyed "METHOD /api/path/:param". A handler
 * (or the route's plain value) is a Reply ({status, body}) or just the body (status
 * 200). Unmatched requests get
 * 404 `test.unmatched`. All calls are recorded.
 */
export function mockApi(given: Record<string, Handler | object>) {
  const calls: Call[] = []
  const routes = { ...DEFAULTS, ...given }
  const table = Object.entries(routes).map(([key, handler]) => {
    const [method, pattern] = key.split(' ') as [string, string]
    const names: string[] = []
    const regex = new RegExp(
      '^' + pattern.replace(/:(\w+)/g, (_, name: string) => (names.push(name), '([^/]+)')) + '$',
    )
    return { method, regex, names, handler }
  })

  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const request = new Request(input, init)
    const url = new URL(request.url)
    const text = request.method === 'GET' ? '' : await request.text()
    const call: Call = {
      method: request.method,
      path: url.pathname,
      query: url.searchParams,
      // JSON bodies parsed; raw uploads (files, archives) kept as text.
      body: text && isJson(request) ? JSON.parse(text) : text || undefined,
      headers: request.headers,
    }
    calls.push(call)
    for (const route of table) {
      const match = route.method === call.method && route.regex.exec(call.path)
      if (!match) continue
      const params = Object.fromEntries(route.names.map((n, i) => [n, match[i + 1] ?? '']))
      const result =
        typeof route.handler === 'function' ? await route.handler(call, params) : route.handler
      const reply: Reply = isReply(result) ? result : { body: result }
      return respond(reply.status ?? 200, reply.body, reply.headers)
    }
    return respond(404, { error: { code: 'test.unmatched', message: call.path, trace_id: '0' } })
  })
  return {
    calls,
    find: (method: string, path: string) =>
      calls.filter((c) => c.method === method && c.path === path),
  }
}

function isJson(request: Request): boolean {
  return (request.headers.get('Content-Type') ?? 'application/json').includes('json')
}

function isReply(value: unknown): value is Reply {
  return (
    typeof value === 'object' &&
    value !== null &&
    ('status' in value || 'body' in value) &&
    Object.keys(value).every((k) => ['status', 'body', 'headers'].includes(k))
  )
}

function respond(status: number, body: unknown, headers: Record<string, string> = {}): Response {
  if (status === 204 || body === undefined) return new Response(null, { status })
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  })
}

export function apiError(
  status: number,
  code: string,
  message = code,
  details?: Record<string, unknown>,
): Reply {
  const error = { code, message, trace_id: '4bf92f3577b34da6a3ce929d0e0e4736' }
  return { status, body: { error: details ? { ...error, details } : error } }
}

export function page<T>(items: T[], next_cursor: string | null = null): Page<T> {
  return { items, next_cursor }
}

export const ADMIN_PERMISSIONS: Permission[] = [
  'audit.read',
  'directory.read',
  'group.manage',
  'space.create',
  'user.manage',
]

let counter = 0
const id = () => `00000000-0000-7000-8000-${String(++counter).padStart(12, '0')}`

export function makeUser(overrides: Partial<User> = {}): User {
  return {
    id: id(),
    email: 'lea@example.com',
    name: 'Lea Löwe',
    system_role: 'member',
    is_active: true,
    locale: 'de',
    // This machine's, as the app stores it for whoever has none (`profile/zoneOffer.ts`).
    time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    last_login_at: null,
    awaiting_approval_since: null,
    version: 1,
    ...overrides,
  }
}

export function makeMe(permissions: Permission[], user: Partial<Me['user']> = {}): Me {
  return {
    user: {
      ...makeUser({ email: 'me@example.com', name: 'Mia Muster' }),
      position: '',
      introduction: '',
      photo_tag: null,
      ...user,
    },
    org: { id: id(), name: 'Beispiel GmbH' },
    permissions,
    ai_model: null,
    session_limits: { idle_hours: 24, ttl_hours: 168 },
  }
}

export function makeEntry(overrides: Partial<DirectoryEntry> = {}): DirectoryEntry {
  return { type: 'user', id: id(), name: 'Lea Löwe', ...overrides }
}

export function makeSpace(overrides: Partial<Space> = {}): Space {
  return {
    id: id(),
    kind: 'team',
    name: 'Projekt Apfel',
    description: null,
    icon: null,
    owner_user_id: null,
    version: 1,
    my_role: 'admin',
    ai_policy: 'any',
    allowed_locations: [],
    agent_write_policy: 'propose',
    review_interval_days: null,
    team: null,
    kept_by_ai: false,
    ...overrides,
  }
}

export function makePage(overrides: Partial<WikiPage> = {}): WikiPage {
  const pageId = overrides.id ?? id()
  return {
    id: pageId,
    space_id: 'space-1',
    parent_id: null,
    title: 'Handbuch',
    slug: 'handbuch',
    path: 'handbuch',
    status: 'published',
    sort_order: 0,
    properties: '',
    property_list: null,
    content_md: '# Handbuch\n\nWillkommen.',
    tags: [],
    version: 1,
    collab_generation: 0,
    no_ai: false,
    created_at: '2026-11-12T10:00:00Z',
    updated_at: '2026-11-12T10:00:00Z',
    published_at: '2026-11-12T10:00:00Z',
    reviewed_at: '2026-11-12T10:00:00Z',
    review_due: false,
    is_template: false,
    created_by: { type: 'user', id: 'author' },
    updated_by: { type: 'user', id: 'author' },
    ...overrides,
  }
}

/** The tree entry of a page. */
export function nodeOf(page: WikiPage): TreeNode {
  const { id, parent_id, title, slug, path, status, sort_order, tags, review_due, is_template } =
    page
  return { id, parent_id, title, slug, path, status, sort_order, tags, review_due, is_template }
}

export function makeTag(overrides: Partial<Tag> = {}): Tag {
  return { id: id(), name: 'Anleitung', color: '#2563eb', space_id: null, version: 1, ...overrides }
}

export function makeAttachment(overrides: Partial<Attachment> = {}): Attachment {
  const attachmentId = overrides.id ?? id()
  return {
    id: attachmentId,
    page_id: 'page-1',
    filename: 'plan.pdf',
    mime: 'application/pdf',
    size: 2048,
    sha256: 'a'.repeat(64),
    url: `/api/attachments/${attachmentId}`,
    created_at: '2026-11-12T10:00:00Z',
    uploaded_by: { type: 'user', id: 'author' },
    no_ai: false,
    version: 1,
    conversion: null,
    ...overrides,
  }
}

export function makeVersion(
  number: number,
  overrides: Partial<VersionSummary> = {},
): VersionSummary {
  return {
    number,
    title: 'Handbuch',
    label: null,
    change_summary: null,
    source: 'human',
    author: { type: 'user', id: 'author', name: 'Lea Löwe' },
    created_at: '2026-11-12T10:00:00Z',
    ai: false,
    run_id: null,
    ...overrides,
  }
}

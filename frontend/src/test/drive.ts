import type { DriveAccount, DriveItem, DriveLink } from '@/features/drive/queries'

/** A Drive link as the API lists it (stored fields only; Google is never asked). */
/** The types the server's register takes over that tests use (`convertible` comes
 *  from the server, `drive/takeover.CONVERTERS`; review M11 R7-4). */
const TAKES_OVER: ReadonlySet<string> = new Set([
  'application/vnd.google-apps.document',
  'text/plain',
  'text/markdown',
  'text/html',
])

function takesOver(mime: string, kind: string): boolean {
  return kind !== 'folder' && TAKES_OVER.has(mime)
}

/** Google's own types have no bytes to copy (`copyable`, `drive/fetching.py`). */
const copies = (mime: string): boolean => !mime.startsWith('application/vnd.google-apps.')

export function makeDriveLink(overrides: Partial<DriveLink> = {}): DriveLink {
  const mime = overrides.mime ?? 'application/vnd.google-apps.document'
  return {
    convertible: takesOver(mime, overrides.kind ?? 'file'),
    copyable: copies(mime),
    id: 'link-1',
    added_by_id: 'u-1',
    added_by_type: 'user',
    created_at: '2026-12-01T09:00:00Z',
    file_id: 'file-1',
    kind: 'file',
    locked_elsewhere: false,
    mime: 'application/vnd.google-apps.document',
    no_ai: false,
    page_id: 'page-1',
    space_id: 'space-1',
    target: 'page',
    ticket_id: null,
    title: 'Angebot 2027',
    version: 1,
    via_space: false,
    walk_truncated: false,
    walked_at: null,
    web_link: 'https://drive.google.com/open?id=file-1',
    ...overrides,
  }
}

export function makeDriveAccount(overrides: Partial<DriveAccount> = {}): DriveAccount {
  return {
    id: 'acc-1',
    label: 'Arbeit',
    last_code: null,
    ownership: 'person',
    pause_code: null,
    space_id: null,
    state: 'active',
    version: 1,
    ...overrides,
  }
}

export function makeDriveItem(overrides: Partial<DriveItem> = {}): DriveItem {
  const mime = overrides.mime ?? 'application/pdf'
  return {
    convertible: takesOver(mime, overrides.kind ?? 'file'),
    copyable: copies(mime),
    id: 'file-2',
    kind: 'file',
    mime: 'application/pdf',
    modified: '2026-11-30T12:00:00Z',
    name: 'Plan.pdf',
    size: 2048,
    web_link: 'https://drive.google.com/open?id=file-2',
    ...overrides,
  }
}

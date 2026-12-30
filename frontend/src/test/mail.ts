import type { Draft, ListedMail, Mail, MailRef, Mailbox } from '@/features/mail/queries'

/** A mailbox as the API lists it (never a password; IMAP unless said otherwise). */
export function makeMailbox(overrides: Partial<Mailbox> = {}): Mailbox {
  return {
    id: 'box-1',
    kind: 'imap',
    address: 'ada@example.com',
    label: 'Arbeit',
    ownership: 'person',
    space_id: null,
    username: null,
    imap_host: 'imap.example.com',
    imap_port: 993,
    imap_security: 'tls',
    smtp_host: 'smtp.example.com',
    smtp_port: 465,
    smtp_security: 'tls',
    file_sent: true,
    state: 'active',
    pause_code: null,
    last_code: null,
    route_version: 1,
    intake: false,
    intake_since: null,
    last_polled_at: null,
    ai_access: false,
    agents_send: false,
    version: 1,
    ...overrides,
  }
}

export function makeListedMail(overrides: Partial<ListedMail> = {}): ListedMail {
  return {
    remote_id: '7-1',
    subject: 'Angebot',
    sender: { name: 'Bob Beispiel', address: 'bob@example.org' },
    date: '2026-12-01T09:00:00Z',
    received_at: '2026-12-01T09:00:05Z',
    size: 2048,
    seen: true,
    has_attachments: false,
    ...overrides,
  }
}

export function makeMail(overrides: Partial<Mail> = {}): Mail {
  return {
    remote_id: '7-1',
    subject: 'Angebot',
    sender: { name: 'Bob Beispiel', address: 'bob@example.org' },
    reply_to: [],
    to: [{ name: 'Ada', address: 'ada@example.com' }],
    cc: [],
    date: '2026-12-01T09:00:00Z',
    message_id: '<m1@example.org>',
    in_reply_to: null,
    references: [],
    text: 'Guten Tag,\nanbei das Angebot.',
    truncated: false,
    from_html: false,
    attachments: [],
    attachments_complete: true,
    problems: [],
    ...overrides,
  }
}

export function makeDraft(overrides: Partial<Draft> = {}): Draft {
  return {
    id: 'draft-1',
    mailbox_id: 'box-1',
    author_type: 'user',
    author_id: 'u-1',
    to: [{ name: 'Bob', address: 'bob@example.org' }],
    cc: [],
    subject: 'Re: Angebot',
    text: 'Danke!',
    reply: true,
    mail_ref_id: null,
    state: 'draft',
    sending_at: null,
    ended_at: null,
    last_code: null,
    version: 1,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    ...overrides,
  }
}

export function makeMailRef(overrides: Partial<MailRef> = {}): MailRef {
  return {
    id: 'ref-1',
    kind: 'ticket',
    space_id: 'space-1',
    can_open: true,
    mailbox_id: 'box-1',
    remote_id: '7-1',
    created_at: '2026-12-01T11:00:00Z',
    ...overrides,
  }
}

/** The query keys of mail (plan M11 task 16). Keys under `mail` read only what the
 *  system stores (mailboxes, apps, drafts, the mail refs of a ticket): a `resync` or an
 *  `access.changed` refreshes them freely. What asks the mail server or Google (an
 *  inbox, a search, a mail) counts against 120 asks a person in 10 minutes and nothing
 *  of it is stored, so those keys lie outside `mail` and nothing refreshes them on its
 *  own (as Drive's `googleKeys`). */
export const mailKeys = {
  all: ['mail'] as const,
  /** Mine and the team mailboxes of the spaces I read mail in (`GET /api/mailboxes`). */
  mailboxes: ['mail', 'mailboxes'] as const,
  /** The mail apps one connects Gmail through (`GET /api/mail/apps`). */
  apps: ['mail', 'apps'] as const,
  drafts: ['mail', 'drafts'] as const,
  mailboxDrafts: (mailboxId: string) => ['mail', 'drafts', mailboxId] as const,
  draft: (draftId: string) => ['mail', 'draft', draftId] as const,
  refs: ['mail', 'refs'] as const,
  ticketRefs: (ticketNumber: number) => ['mail', 'refs', ticketNumber] as const,
}

/** The first part of every key that asks a mail server: `access.changed` leaves them
 *  alone (`features/messaging/live.ts`). */
export const MAIL_PROVIDER_ROOT = 'mail-provider'

/** Asking the mail server: never refreshed on its own (no live event, no `resync`, no
 *  `access.changed`, no reconnect, no retry of an answer). A mailbox's keys go together
 *  (`mailbox`) when the mailbox changes (checked, connected again, let go). */
export const providerKeys = {
  mailbox: (mailboxId: string) => [MAIL_PROVIDER_ROOT, mailboxId] as const,
  inbox: (mailboxId: string) => [MAIL_PROVIDER_ROOT, mailboxId, 'inbox'] as const,
  search: (mailboxId: string, q: string) => [MAIL_PROVIDER_ROOT, mailboxId, 'search', q] as const,
  message: (mailboxId: string, remoteId: string) =>
    [MAIL_PROVIDER_ROOT, mailboxId, 'message', remoteId] as const,
}

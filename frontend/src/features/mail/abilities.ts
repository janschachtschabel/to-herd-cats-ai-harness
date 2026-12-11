import type { Me, SpaceRole } from '@/lib/api'
import type { Mailbox } from './queries'

/** What a person may do with mail, decided only from `/auth/me`'s permissions and a
 *  space's `my_role` (CLAUDE.md rule 12); the server judges every action again.
 *  Mirrors `SPACE_ACTION_MIN_ROLE` in core/permissions.py (plan M11 decision 4). */
export interface MailAbilities {
  /** `mail.connect`: her own mailboxes (an active non-guest while mail is on). */
  connect: boolean
  /** `mail.manage`: the switch, the mail apps and the overview (admins). */
  manage: boolean
  /** `mail.read` (editor, as the server: a team mailbox holds outside mail; open
   *  spaces make everyone a viewer): the team mailbox's inbox, taking mail over. */
  read: boolean
  /** `mail.send` (editor): drafts and sending from the team mailbox. */
  send: boolean
  /** `mail.moderate` (moderator): connecting the team mailbox, its intake. */
  moderate: boolean
}

const RANK: Record<SpaceRole, number> = { viewer: 0, editor: 1, moderator: 2, admin: 3 }

export function mailAbilities(
  me: Me | null | undefined,
  role: SpaceRole | null | undefined,
): MailAbilities {
  const rank = role ? RANK[role] : -1
  const holds = (permission: 'mail.connect' | 'mail.manage') =>
    me?.permissions.includes(permission) ?? false
  return {
    connect: holds('mail.connect'),
    manage: holds('mail.manage'),
    read: rank >= RANK.editor,
    send: rank >= RANK.editor,
    moderate: rank >= RANK.moderator,
  }
}

/** What she may do with one mailbox she was listed: her own while she holds
 *  `mail.connect` (letting go of it always); a space's by her role there. `manage`:
 *  checking, connecting again, changing and letting go. */
export interface MailboxAbilities {
  read: boolean
  send: boolean
  manage: boolean
  /** Letting go of it (her own needs no switch, review M11 R1-4). */
  disconnect: boolean
  /** The intake switch (a space's mailbox, `mail.moderate`). */
  intake: boolean
}

export function mailboxAbilities(
  me: Me | null | undefined,
  mailbox: Pick<Mailbox, 'ownership'>,
  role: SpaceRole | null | undefined,
): MailboxAbilities {
  const abilities = mailAbilities(me, role)
  if (mailbox.ownership === 'person') {
    const usable = abilities.connect
    return { read: usable, send: usable, manage: usable, disconnect: true, intake: false }
  }
  return {
    read: abilities.read,
    send: abilities.send,
    manage: abilities.moderate && abilities.connect,
    disconnect: abilities.moderate,
    intake: abilities.moderate,
  }
}

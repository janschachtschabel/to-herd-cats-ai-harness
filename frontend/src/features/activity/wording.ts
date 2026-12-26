import type { TFunction } from 'i18next'
import type { ActivityEntry } from '@/lib/api'

const PAUSE_REASONS = ['owner', 'failing', 'manual'] as const

/** Why an automation is paused, as one sentence naming its agent (the entry's author);
 *  with no reason left it runs again, and the sentence says so. */
export function automationText(t: TFunction, entry: ActivityEntry): string {
  const agent = entry.author?.name ?? t('messaging.message.unknownAuthor')
  const reason = entry.automation?.paused_reason ?? null
  if (reason === null) return t('activity.automation.resumed', { agent })
  if (reason === 'owner' && entry.automation?.agent_lost_space)
    return t('activity.automation.agentLostSpace', { agent })
  const known = (PAUSE_REASONS as readonly string[]).includes(reason)
  return t(`activity.automation.${known ? reason : 'paused'}`, { agent })
}

/** A self-registered account (the entry's author) awaiting approval, or decided since. */
export function signupText(t: TFunction, entry: ActivityEntry): string {
  const name = entry.author?.name ?? t('messaging.message.unknownAuthor')
  return t(entry.account?.awaiting ? 'activity.signup.waiting' : 'activity.signup.decided', {
    name,
  })
}

const DRIVE_STATES = ['needs_reconnect', 'paused', 'active'] as const

/** A Drive connection that needs a new consent (plan M11 task 3): the person's own, or
 *  a space's (to its moderators), by its state now: still waiting, paused since, or
 *  connected again. */
export function driveText(
  t: TFunction,
  entry: ActivityEntry,
  spaceNames: ReadonlyMap<string, string>,
): string {
  const account = entry.drive_account
  const label = account?.label ?? ''
  const found = DRIVE_STATES.find((state) => state === account?.state) ?? 'needs_reconnect'
  if (!account?.space_id) return t(`activity.driveReconnect.person.${found}`, { label })
  const space = spaceNames.get(account.space_id)
  if (space === undefined) return t(`activity.driveReconnect.anySpace.${found}`, { label })
  return t(`activity.driveReconnect.space.${found}`, { label, space })
}

const MAIL_STATES = ['needs_reconnect', 'paused', 'failing', 'active'] as const
const INTAKE_LIMITED = 'mail.intake_limited'

/** A mailbox that rests (plan M11 task 15a, `mail_paused`): the person's own, or a
 *  space's (to its moderators), by its state now; never its address. */
export function mailText(
  t: TFunction,
  entry: ActivityEntry,
  spaceNames: ReadonlyMap<string, string>,
): string {
  const mailbox = entry.mailbox
  const label = mailbox?.label ?? null
  // A mailbox without a label of its own is named by whose it is, never by its
  // address (the API leaves such a label out, review R15a-2).
  const base = label === null ? 'activity.mailPaused.unnamed' : 'activity.mailPaused'
  const state = MAIL_STATES.find((known) => known === mailbox?.state) ?? 'needs_reconnect'
  // An intake that reached its hour's tickets (task 15b) stays active: say so.
  const found = state === 'active' && mailbox?.last_code === INTAKE_LIMITED ? 'limited' : state
  if (!mailbox?.space_id) return t(`${base}.person.${found}`, { label })
  const space = spaceNames.get(mailbox.space_id)
  if (space === undefined) return t(`${base}.anySpace.${found}`, { label })
  return t(`${base}.space.${found}`, { label, space })
}

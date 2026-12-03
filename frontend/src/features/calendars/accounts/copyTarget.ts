import type { Link } from './queries'

/** The links an account's invitations may be copied to: its two-way ones (the server
 *  refuses any other, 409 `calendar_sync.copy_target_not_two_way`), and the stored target
 *  whatever its mode, so the choice shows what is stored. */
export function copyChoices(links: readonly Link[], stored: string | null): Link[] {
  return links.filter((link) => link.mode === 'two_way' || link.id === stored)
}

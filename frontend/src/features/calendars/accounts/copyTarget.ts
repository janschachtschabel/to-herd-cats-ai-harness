import type { Link } from './queries'

/** The links an account's invitations may be copied to: its two-way ones that are
 *  still read and sent (`ok`; the server refuses any other, and clears a target that
 *  turns too large or gone, M10b-A-5), and the stored target whatever it is, so the
 *  choice shows what is stored. */
export function copyChoices(links: readonly Link[], stored: string | null): Link[] {
  return links.filter(
    (link) => (link.mode === 'two_way' && link.state === 'ok') || link.id === stored,
  )
}

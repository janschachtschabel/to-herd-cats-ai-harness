import { useApprovalDiff, type Approval } from './queries'

/** Whether the person asked may release the call from this card: not a personal one
 *  whose content cannot be shown in full (its diff beyond the limit; the server
 *  refuses it too, `approval.not_shown_in_full`), nor a `send_mail` whose draft or
 *  mailbox changed since (`mail.stale`: releasing it would send nothing). */
export function useReleasable(approval: Approval): boolean {
  const personal = approval.personal === true && approval.args !== null
  const diff = useApprovalDiff(approval.id, personal && approval.diff_url !== null)
  if (approval.mail?.stale) return false
  return !(personal && approval.diff_url !== null && diff.data === null)
}

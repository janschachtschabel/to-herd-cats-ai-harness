/** How Google's consent ended (`oauth/flow.Outcome`; `connectors/rules.py` sends the
 *  browser to `/drive/connected?status=…`). */
export const OUTCOMES = [
  'connected',
  'denied',
  'failed',
  'invalid',
  'issuer_mismatch',
  'other_account',
] as const
export type Outcome = (typeof OUTCOMES)[number]

export function outcomeOf(value: unknown): Outcome | undefined {
  return OUTCOMES.includes(value as Outcome) ? (value as Outcome) : undefined
}

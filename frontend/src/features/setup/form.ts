import { components } from '../../../openapi.json'
import type { Schemas } from '@/lib/api'
import type { Locale } from '@/lib/i18n'
import { bodySchema } from '@/lib/schemas'

/** The wizard's body as the API checks it (`SetupIn`, derived from `openapi.json`). */
export const setupSchema = bodySchema('SetupIn')

/** The shortest password the API takes (`core/password_rule.PASSWORD_MIN_LENGTH`). */
export const PASSWORD_MIN: number = components.schemas.SetupIn.properties.password.minLength

/** What the second step asks; the zone '' for none. */
export interface Account {
  org_name: string
  name: string
  email: string
  password: string
  time_zone: string
}

export type AccountField = keyof Account

export const FIELDS: readonly AccountField[] = [
  'org_name',
  'name',
  'email',
  'password',
  'time_zone',
]

export function emptyAccount(zone: string): Account {
  return { org_name: '', name: '', email: '', password: '', time_zone: zone }
}

/** The body sent: texts trimmed (the password as typed), no empty zone. */
export function setupBody(code: string, account: Account, locale: Locale): Schemas['SetupIn'] {
  return {
    code,
    org_name: account.org_name.trim(),
    name: account.name.trim(),
    email: account.email.trim(),
    password: account.password,
    locale,
    time_zone: account.time_zone || null,
  }
}

/** Each field of the second step the API would refuse, with its message (worded by
 *  `lib/schemas` in the language in use). */
export function accountProblems(account: Account): Partial<Record<AccountField, string>> {
  const result = setupSchema.safeParse(setupBody('-', account, 'de'))
  const problems: Partial<Record<AccountField, string>> = {}
  if (result.success) return problems
  for (const issue of result.error.issues) {
    const field = FIELDS.find((name) => name === issue.path[0])
    if (field && !problems[field]) problems[field] = issue.message
  }
  return problems
}

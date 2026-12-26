import type { TFunction } from 'i18next'
import { codeText } from '@/lib/errors'
import type { DetailWords } from './describe'

// Details whose words are those of the page where the value is set.
const SHARED: Record<string, string> = {
  role: 'roles',
  system_role: 'systemRoles',
  member_type: 'principals',
  ai_policy: 'ai.policy.values',
  allowed_locations: 'ai.locations',
  data_location: 'ai.locations',
  agent_write_policy: 'spaces.agentWrite.values',
  locale: 'userMenu.locales',
  tool: 'agents.tools.names',
}

// Details that hold a reason as a code (several joined by commas).
const CODES: readonly string[] = ['code', 'error_code']

/** What a name inside an object stands for: an area of the chat, a tool. */
const INNER: Record<string, (name: string) => string> = {
  areas: (name) => `assistant.areas.${name}.label`,
  tools: (name) => `agents.tools.names.${name}`,
  prices: (name) => `audit.inner.prices.${name}`,
}

const isPlain = (value: string) => /^[a-z0-9_]+$/.test(value)

/** The words for names and values of an entry's details; what has none (a name, a
 *  model, a typed reason) shows as it was written. */
export function detailWords(t: TFunction): DetailWords {
  const word = (key: string, otherwise: string) => t(key, { defaultValue: otherwise })
  const key = (name: string) => word(`audit.detailKeys.${name}`, name)
  const code = (one: string) =>
    codeText(t, one) || t(`backup.codes.${one}`, { defaultValue: '' }) || one
  return {
    key,
    value: (name, value) => {
      if (CODES.includes(name)) return value.split(',').map(code).join(' ')
      if (!isPlain(value)) return value
      const shared = SHARED[name]
      return word(shared ? `${shared}.${value}` : `audit.words.${name}.${value}`, value)
    },
    inner: (outer, name) => {
      const named = isPlain(name) ? INNER[outer]?.(name) : undefined
      return named ? word(named, key(name)) : key(name)
    },
    flag: (on) => t(on ? 'audit.values.on' : 'audit.values.off'),
    changed: t('audit.values.changed'),
  }
}

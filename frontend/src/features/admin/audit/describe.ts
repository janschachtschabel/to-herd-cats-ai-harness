/** How names and values of details are shown; the identity by default. */
export interface DetailWords {
  key: (key: string) => string
  value: (key: string, value: string) => string
  /** A switch's value (`true`/`false`), e.g. „an“/„aus“. */
  flag?: (on: boolean) => string
}

const AS_IS: DetailWords = { key: (key) => key, value: (_key, value) => value }

function isChange(value: object): value is { from?: unknown; to?: unknown } {
  const keys = Object.keys(value)
  return keys.length > 0 && keys.every((key) => key === 'from' || key === 'to')
}

/** One value: a switch in words, a change `{from, to}` as `from → to`, a list joined,
 *  any other object as JSON (Task 7's A3). */
function show(key: string, value: unknown, words: DetailWords): string {
  if (value === null || value === undefined) return '–'
  if (typeof value === 'boolean') return words.flag ? words.flag(value) : String(value)
  if (Array.isArray(value)) return value.map((item) => show(key, item, words)).join(', ') || '–'
  if (typeof value === 'object') {
    if (isChange(value)) return `${show(key, value.from, words)} → ${show(key, value.to, words)}`
    return JSON.stringify(value)
  }
  return words.value(key, String(value))
}

/** An entry's details as one short line, e.g. `name: A → B, role: editor`. Ids of
 *  members are left out; they say nothing to a reader. */
export function summarizeDetails(
  details: Record<string, unknown> | null | undefined,
  words: DetailWords = AS_IS,
): string {
  if (!details) return ''
  const parts: string[] = []
  for (const [key, value] of Object.entries(details)) {
    if (key === 'member_id') continue
    if (key === 'changes' && value && typeof value === 'object') {
      for (const [field, change] of Object.entries(value as Record<string, unknown>)) {
        const { from, to } = (change ?? {}) as { from?: unknown; to?: unknown }
        parts.push(`${words.key(field)}: ${show(field, from, words)} → ${show(field, to, words)}`)
      }
      continue
    }
    parts.push(`${words.key(key)}: ${show(key, value, words)}`)
  }
  return parts.join(', ')
}

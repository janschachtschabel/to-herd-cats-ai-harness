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

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i

const isId = (value: unknown) => typeof value === 'string' && UUID.test(value)
const isIds = (value: unknown): value is string[] =>
  Array.isArray(value) && value.length > 0 && value.every(isId)

/** The ids an entry's details hold, one a line (`space_id: …`), for who follows one up:
 *  the summary leaves them out. */
export function detailIds(details: Record<string, unknown> | null | undefined): string | undefined {
  const lines = Object.entries(details ?? {})
    .filter(([, value]) => isId(value) || isIds(value))
    .map(([key, value]) => `${key}: ${isIds(value) ? value.join(', ') : String(value)}`)
  return lines.length > 0 ? lines.join('\n') : undefined
}

/** An entry's details as one short line, e.g. `name: A → B, role: editor`. Ids say
 *  nothing to a reader: one is left out, a list of them is its number. */
export function summarizeDetails(
  details: Record<string, unknown> | null | undefined,
  words: DetailWords = AS_IS,
): string {
  if (!details) return ''
  const parts: string[] = []
  for (const [key, value] of Object.entries(details)) {
    if (isId(value) || key === 'member_id') continue
    if (isIds(value)) {
      parts.push(`${words.key(key)}: ${value.length}`)
      continue
    }
    if (key === 'fields' && Array.isArray(value)) {
      parts.push(
        `${words.key(key)}: ${value.map((field) => words.key(String(field))).join(', ') || '–'}`,
      )
      continue
    }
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

/** How names and values of details are shown; the identity by default. */
export interface DetailWords {
  key: (key: string) => string
  value: (key: string, value: string) => string
  /** What a name inside an object is called, e.g. an area of the chat's setup. */
  inner?: (key: string, name: string) => string
  /** A switch's value (`true`/`false`), e.g. „an“/„aus“. */
  flag?: (on: boolean) => string
  /** What stands for a change from one id to another. */
  changed?: string
}

const AS_IS: DetailWords = { key: (key) => key, value: (_key, value) => value }

function isChange(value: object): value is { from?: unknown; to?: unknown } {
  const keys = Object.keys(value)
  return keys.length > 0 && keys.every((key) => key === 'from' || key === 'to')
}

/** One value: a switch in words, a change `{from, to}` as `from → to`, a list joined,
 *  any other object as its names and values, ids left out; never JSON. */
function show(key: string, value: unknown, words: DetailWords): string {
  if (value === null || value === undefined) return '–'
  if (typeof value === 'boolean') return words.flag ? words.flag(value) : String(value)
  if (Array.isArray(value)) return value.map((item) => show(key, item, words)).join(', ') || '–'
  if (typeof value === 'object') {
    if (isChange(value)) return `${show(key, value.from, words)} → ${show(key, value.to, words)}`
    return namesAndValues(key, value, words) || '–'
  }
  return words.value(key, String(value))
}

/** `Name: Wert, Name: Wert`; an object inside it stands in brackets. */
function namesAndValues(key: string, value: object, words: DetailWords): string {
  const name = words.inner ?? ((_key: string, inner: string) => words.key(inner))
  return Object.entries(value)
    .filter(([, inner]) => !isId(inner) && !isIds(inner))
    .map(([inner, held]) => {
      const shown = show(key, held, words)
      const nested = held && typeof held === 'object' && !Array.isArray(held)
      return `${name(key, inner)}: ${nested ? `(${shown})` : shown}`
    })
    .join(', ')
}

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i

const isId = (value: unknown) => typeof value === 'string' && UUID.test(value)
const isIds = (value: unknown): value is string[] =>
  Array.isArray(value) && value.length > 0 && value.every(isId)

type Change = { from?: unknown; to?: unknown }

const movesIds = ({ from, to }: Change) => [from, to].some((end) => isId(end) || isIds(end))

function changesOf(details: Record<string, unknown>): [string, Change][] {
  const changes = details.changes
  if (!changes || typeof changes !== 'object' || Array.isArray(changes)) return []
  return Object.entries(changes).map(([field, change]) => [field, (change ?? {}) as Change])
}

const plain = (value: unknown) => (Array.isArray(value) ? value.join(', ') : String(value ?? '–'))

/** The ids an entry's details hold, one a line (`space_id: …`), for who follows one up:
 *  the summary leaves them out. */
export function detailIds(details: Record<string, unknown> | null | undefined): string[] {
  if (!details) return []
  return [
    ...Object.entries(details)
      .filter(([, value]) => isId(value) || isIds(value))
      .map(([key, value]) => `${key}: ${plain(value)}`),
    ...changesOf(details)
      .filter(([, change]) => movesIds(change))
      .map(([field, { from, to }]) => `${field}: ${plain(from)} → ${plain(to)}`),
  ]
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
    if ((key === 'fields' || key === 'changes') && Array.isArray(value)) {
      parts.push(
        `${words.key(key)}: ${value.map((field) => words.key(String(field))).join(', ') || '–'}`,
      )
      continue
    }
    if (key === 'changes' && value && typeof value === 'object') {
      for (const [field, change] of changesOf(details)) {
        const { from, to } = change
        if (movesIds(change)) {
          parts.push(`${words.key(field)}: ${words.changed ?? '…'}`)
          continue
        }
        parts.push(`${words.key(field)}: ${show(field, from, words)} → ${show(field, to, words)}`)
      }
      continue
    }
    const shown = show(key, value, words)
    const nested = value && typeof value === 'object' && !Array.isArray(value) && !isChange(value)
    parts.push(`${words.key(key)}${nested ? ` (${shown})` : `: ${shown}`}`)
  }
  return parts.join(', ')
}

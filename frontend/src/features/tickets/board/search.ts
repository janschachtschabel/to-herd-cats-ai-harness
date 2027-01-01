import { KINDS } from '../display'
import type { BoardFilters } from './queries'

const ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** The board as it stands in the address (`/spaces/<id>/board?…`), so a reload or a
 *  shared link keeps it (module review M4b, finding 9): the filters and, with
 *  `group=assignee`, the daily view, and the ticket open beside it. */
export interface BoardSearch extends BoardFilters {
  group?: 'assignee'
  /** The ticket open beside the board, by its number. */
  ticket?: number
}

const id = (value: unknown) =>
  typeof value === 'string' && ID.test(value) ? value.toLowerCase() : undefined

const MAX_NUMBER = 2 ** 31 - 1

const numberOf = (value: unknown) => {
  const number = typeof value === 'string' ? Number(value) : value
  return typeof number === 'number' &&
    Number.isInteger(number) &&
    number > 0 &&
    number <= MAX_NUMBER
    ? number
    : undefined
}

const idOr = <T extends string>(words: readonly T[], value: unknown): string | undefined =>
  words.includes(value as T) ? (value as T) : id(value)

/** The address's board, each key only if valid (the router's `validateSearch`); every
 *  key is present (undefined if invalid), so an invalid value is not kept. */
export function boardSearch(search: Record<string, unknown>): BoardSearch {
  const q = typeof search.q === 'string' ? search.q.trim().slice(0, 200) : ''
  return {
    group: search.group === 'assignee' ? 'assignee' : undefined,
    assignee: idOr(['me', 'none'], search.assignee),
    kind: KINDS.includes(search.kind as never) ? (search.kind as BoardFilters['kind']) : undefined,
    tag: id(search.tag),
    epic: id(search.epic),
    sprint: idOr(['none', 'all'], search.sprint),
    q: q || undefined,
    ticket: numberOf(search.ticket),
  }
}

/** Whether anything narrows the board besides its grouping. */
export function isNarrowed({
  group: _group,
  ticket: _ticket,
  sprint,
  ...rest
}: BoardSearch): boolean {
  return (
    (sprint !== undefined && sprint !== 'all') || Object.values(rest).some((v) => v !== undefined)
  )
}

import type { InfiniteData, QueryClient, QueryKey } from '@tanstack/react-query'
import { useState } from 'react'
import type { Page } from '@/lib/api'
import { isConflict } from './forms'

/** A form saves at the version its input was made at, never at the live query's: a
 *  refetch in the background would carry the input over someone else's change unseen.
 *  After a 409 it saves at the current version, sends only what was changed here and
 *  names what somebody else changed meanwhile (`ChangedMeanwhile`; audit 5, AU6-2,
 *  AU7-6). */

interface Versioned {
  version: number
}

type Groups = readonly (readonly string[])[]

const same = (a: unknown, b: unknown) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null)

/** The keys two bodies differ in, but for `version`. */
export function changedKeys(before: object, after: object): string[] {
  const was = before as Record<string, unknown>
  const now = after as Record<string, unknown>
  return [...new Set([...Object.keys(was), ...Object.keys(now)])].filter(
    (key) => key !== 'version' && !same(was[key], now[key]),
  )
}

/** Of the `typed` body only what differs from `before`, at `version`. Fields of one
 *  group in `together` make sense only with each other: one changed sends them all. */
export function changesOf<B extends object>(
  before: B,
  typed: B,
  version: number,
  together: Groups = [],
): Partial<B> & Versioned {
  const changed = new Set(changedKeys(before, typed))
  for (const group of together) {
    if (group.some((key) => changed.has(key))) for (const key of group) changed.add(key)
  }
  const kept = Object.entries(typed).filter(([key]) => changed.has(key))
  return { ...(Object.fromEntries(kept) as Partial<B>), version }
}

/** A dialog's row as it was opened, and the current one once it was loaded again after
 *  a conflict. `bodyOf` makes the body the untouched form would send for a row. */
export function useOpenedRow<R extends Versioned, B extends object>(
  row: R,
  bodyOf: (row: R) => B,
  together: Groups = [],
) {
  const [opened] = useState(row)
  const [current, setCurrent] = useState(row)
  return {
    opened,
    current,
    version: current.version,
    /** What was changed here, at the version to save at. */
    changes: (typed: B) => changesOf(bodyOf(opened), typed, current.version, together),
    /** The body's fields somebody else changed since the row was opened. */
    meanwhile: changedKeys(bodyOf(opened), bodyOf(current)),
    /** The current row; when it cannot be read, the conflict stays and says so. */
    reload: async (load: () => Promise<R | undefined>, after: () => void) => {
      const fresh = await load().catch(() => undefined)
      if (!fresh) return
      setCurrent(fresh)
      after()
    },
  }
}

type Value<V> = Versioned & { value: V }

/** The version a form with one value saves at: the live one while the stored value is
 *  still the one its input was made against. */
export function typedVersion<V>(opened: Value<V>, live: Value<V>): number {
  return same(opened.value, live.value) ? live.version : opened.version
}

/** `typedVersion` for a form whose save failed with `error`: once a conflict was told,
 *  the input stands against the row it was told about. A change after that one is a
 *  conflict of its own (audit 9). */
export function useTypedVersion<V>(opened: Value<V>, live: Value<V>, error: unknown): number {
  const [told, setTold] = useState<{ error: unknown; from: Value<V>; row: Value<V> } | null>(null)
  const kept = told && same(told.from, opened) ? told : null
  const base = kept?.row ?? opened
  if (isConflict(error) && kept?.error !== error && live.version > base.version) {
    setTold({ error, from: opened, row: live })
  }
  return typedVersion(base, live)
}

/** Ticks made here (`id` → wanted) applied to the stored set, so a tick somebody else
 *  made or took away meanwhile stays as it is. */
export function withTicks(
  stored: readonly string[],
  ticks: ReadonlyMap<string, boolean>,
): string[] {
  const set = new Set(stored)
  for (const [id, wanted] of ticks) {
    if (wanted) set.add(id)
    else set.delete(id)
  }
  return [...set]
}

/** A row of a paged list, read again (for rows that have no route of their own). */
export async function freshFromList<R extends { id: string }>(
  queryClient: QueryClient,
  queryKey: QueryKey,
  id: string,
): Promise<R | undefined> {
  await queryClient.refetchQueries({ queryKey, exact: true }, { throwOnError: true })
  const data = queryClient.getQueryData<InfiniteData<Page<R>>>(queryKey)
  return data?.pages.flatMap((page) => page.items).find((row) => row.id === id)
}

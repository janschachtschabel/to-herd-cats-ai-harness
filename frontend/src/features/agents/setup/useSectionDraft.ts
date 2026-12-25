import { useState } from 'react'
import { changedKeys, changesOf, useTypedVersion } from '@/features/shared/opened'

interface Stored<V extends object> {
  value: V
  version: number
}

/** What is typed in one section of an agent's page, until it is saved. It follows what
 *  is stored while untouched; touched, it is judged against what it was typed over, sends
 *  only what differs and names what somebody else changed meanwhile
 *  (`shared/opened.ts`). `together`: fields that go as one. */
export function useSectionDraft<V extends object>(
  live: Stored<V>,
  error: unknown,
  together: readonly (readonly string[])[] = [],
) {
  const [draft, setDraft] = useState<{ value: V; opened: Stored<V> } | null>(null)
  const opened = draft?.opened ?? live
  const value = draft?.value ?? live.value
  const version = useTypedVersion(opened, live, error)
  const changed = changedKeys(opened.value, value).length > 0
  return {
    value,
    changed,
    change: (patch: Partial<V>) =>
      setDraft({ value: { ...value, ...patch }, opened: changed ? opened : live }),
    clear: () => setDraft(null),
    body: () => changesOf(opened.value, value, version, together),
    meanwhile: changed ? changedKeys(opened.value, live.value) : [],
  }
}

import { createContext, useCallback, useContext, useState } from 'react'
import { openAtStart, parse, used, type GroupId, type Memory } from './memory'

const storeOf = (personId: string) => `herd.sidebar:${personId}`

function read(personId: string): Memory {
  try {
    return parse(localStorage.getItem(storeOf(personId)))
  } catch {
    return parse(null)
  }
}

export interface SidebarMemory {
  isOpen: (group: GroupId) => boolean
  recent: (group: GroupId) => readonly string[]
  /** She opened or closed a group herself. */
  choose: (group: GroupId, open: boolean) => void
  /** A page of the group was opened: it unfolds, unless she closed it herself. */
  use: (group: GroupId, item: string) => void
  /** The group unfolds, unless she closed it herself, without counting as used. */
  reveal: (group: GroupId) => void
}

/** One person's sidebar in this browser. Which groups are open without her choice is
 *  settled when the app opens and only grows: nothing folds under her eyes. */
export function useSidebarMemory(personId: string): SidebarMemory {
  const [memory, setMemory] = useState(() => read(personId))
  const [open, setOpen] = useState<ReadonlySet<GroupId>>(() => new Set(openAtStart(memory)))
  const change = useCallback(
    (next: (before: Memory) => Memory) => {
      setMemory(next)
      try {
        // Another tab may have stored since: its changes stay.
        localStorage.setItem(storeOf(personId), JSON.stringify(next(read(personId))))
      } catch {
        // Kept for this page only (storage full or switched off).
      }
    },
    [personId],
  )
  const choose = useCallback(
    (group: GroupId, value: boolean) =>
      change((m) => ({ ...m, choices: { ...m.choices, [group]: value } })),
    [change],
  )
  const reveal = useCallback(
    (group: GroupId) =>
      setOpen((before) => (before.has(group) ? before : new Set([...before, group]))),
    [],
  )
  const use = useCallback(
    (group: GroupId, item: string) => {
      reveal(group)
      change((m) => used(m, group, item))
    },
    [change, reveal],
  )
  return {
    isOpen: (group) => memory.choices[group] ?? open.has(group),
    recent: (group) => memory.items[group] ?? [],
    choose,
    use,
    reveal,
  }
}

export const MemoryContext = createContext<SidebarMemory | null>(null)

export function useMemoryOf(): SidebarMemory {
  const memory = useContext(MemoryContext)
  if (!memory) throw new Error('a sidebar group outside the sidebar')
  return memory
}

import type { Item } from '@/features/boards/canvas/items'
import { makeItem } from './boards'

/** What lies on a board, by id. */
export const board = (...items: Partial<Item>[]) =>
  new Map(items.map((i) => [i.id!, { ...makeItem(), ...i } as Item]))

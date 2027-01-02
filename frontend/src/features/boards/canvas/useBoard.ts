import { useReactFlow } from '@xyflow/react'
import { useCallback, useEffect, useMemo, useState, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { notifyWithUndo } from '@/lib/undo'
import { accepting, newItem, type Tool } from './actions'
import type { BoardContext } from './context'
import type { Extras } from './extras'
import { fitting, hasWords, type End, type Item } from './items'
import { numbers } from './slides'
import { hasRoom } from './store'
import type { BoardSync } from './sync'
import { useBoardFocus } from './useBoardFocus'
import { useFlow } from './useFlow'
import { useImages } from './useImages'
import { useNames } from './useNames'
import { useVotes } from './useVotes'

type Point = { x: number; y: number }

/** What one does on a board, and where one is on it: what is selected, what is being
 *  written, what the last thing she did led to. */
export function useBoard(
  sync: BoardSync,
  extras: Extras,
  items: ReadonlyMap<string, Item>,
  frame: RefObject<HTMLDivElement | null>,
  canEdit: boolean,
) {
  const { t } = useTranslation()
  const { screenToFlowPosition } = useReactFlow()
  const { focus, onFocus } = useBoardFocus(frame, items)
  const [writing, setEditing] = useState<string | null>(null)
  // Somebody may delete what she is writing on: then nothing is being written.
  const editing = writing !== null && items.has(writing) ? writing : null
  const [said, setSaid] = useState<string | null>(null)
  const order = useMemo(() => numbers(items), [items])
  const flow = useFlow(sync, items, useNames(items, order), order)
  const { setSelected, drop: resized } = flow

  useEffect(() => {
    sync.tell = (what) => setSaid(t(`boards.canvas.said.${what}`))
  }, [sync, t])

  const room = useCallback(
    (elements: number, connections: number) => {
      const fits = hasRoom(sync.snapshot().items.values(), { elements, connections })
      setSaid(fits ? null : t('errors.board.full'))
      return fits
    },
    [sync, t],
  )
  const choose = useCallback(
    (id: string) => {
      setSelected(new Set([id]))
      focus(id)
    },
    [focus, setSelected],
  )
  const vote = useVotes(sync, extras, setSaid)
  const images = useImages(sync, extras, choose)

  const startEditing = useCallback(
    (id: string) => {
      setSelected(new Set([id]))
      const item = sync.snapshot().items.get(id)
      if (item && hasWords(item.kind)) setEditing(id)
    },
    [setSelected, sync],
  )
  const lead = useCallback(
    (id: string, end: End, to: string | undefined) => {
      const line = sync.snapshot().items.get(id)
      if (!line || to === line[end]) return
      const other = end === 'source_id' ? line.target_id : line.source_id
      const thing = to && sync.snapshot().items.get(to)
      if (!thing || to === other) return setSaid(t('boards.canvas.said.twoEnds'))
      setSaid(null)
      sync.edit([[id, { op: 'change', patch: { [end]: to } }]])
    },
    [sync, t],
  )
  const remove = useCallback(
    (wanted: string[]) => {
      const ids = wanted.filter((id) => sync.snapshot().items.has(id))
      if (ids.length === 0) return
      const undo = sync.remove(ids)
      setSelected(new Set())
      focus()
      const count = ids.length
      notifyWithUndo(t, {
        id: 'board-items',
        text: t('boards.canvas.removed', { count }),
        undone: t('boards.canvas.back', { count }),
        undo,
      })
    },
    [focus, setSelected, sync, t],
  )
  const board: BoardContext = useMemo(
    () => ({
      canEdit,
      editing,
      startEditing,
      stopEditing: (goBack: boolean) => {
        const id = editing
        setEditing(null)
        if (goBack && id) focus(id)
      },
      write: sync.write,
      drop: (item: Item, before: string) => {
        const from = fitting(item.kind, before)
        // Somebody else's words in it stay; hers can be had back.
        if (sync.snapshot().items.get(item.id)?.text !== from) sync.write(item, '', from)
        else if (from) remove([item.id])
        else sync.remove([item.id])
      },
      accept: (ids: string[]) => {
        sync.edit(accepting(sync.snapshot().items, ids))
        focus(ids[0])
      },
      remove,
      resized,
      lead,
      vote: (item, symbol) => void vote(item, symbol),
      imageUrl: extras.imageUrl,
    }),
    [canEdit, editing, extras, focus, lead, remove, resized, startEditing, sync, vote],
  )

  const add = (kind: Tool, around: Point, beside = false) => {
    if (!room(1, 0)) return
    const id = crypto.randomUUID()
    sync.edit([[id, { op: 'create', item: newItem(items, id, kind, around, beside) }]])
    startEditing(id)
  }
  const connect = (source_id: string, target_id: string) => {
    if (source_id === target_id || !room(0, 1)) return
    const id = crypto.randomUUID()
    sync.edit([[id, { op: 'create', item: { id, kind: 'connection', source_id, target_id } }]])
    setSelected(new Set([id]))
    return id
  }
  /** The middle of what she sees. */
  const inSight = (): Point => {
    const { left, top, width, height } = frame.current!.getBoundingClientRect()
    return screenToFlowPosition({ x: left + width / 2, y: top + height / 2 })
  }
  const addSticker = (text: string) => {
    if (!room(1, 0)) return
    const id = crypto.randomUUID()
    const item = { ...newItem(items, id, 'sticker', inSight(), true), text }
    sync.edit([[id, { op: 'create', item }]])
    choose(id)
  }

  return {
    flow,
    order,
    board,
    focus,
    onFocus,
    said: [said, images.said].filter(Boolean).join(' ') || null,
    hush: () => {
      setSaid(null)
      images.forget()
    },
    choose,
    inSight,
    add,
    addSticker,
    addImages: images.add,
    connect,
  }
}

import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { NotAPicture } from '@/features/profile/presentation/picture'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { confirmSignedIn, whileSignedIn } from '@/lib/signedIn'
import { newItem } from './actions'
import { isThere, unanswered, type Extras } from './extras'
import type { NewItem } from './items'
import { asBoardPicture } from './picture'
import { hasRoom } from './store'
import type { BoardSync } from './sync'
import { WRITING } from './usePastedImages'

/** Puts pictures on the board, one after the other; each shows once it is stored. What
 *  became of them is said apart from everything else, as it comes later. */
export function useImages(sync: BoardSync, extras: Extras, made: (id: string) => void) {
  const { t } = useTranslation()
  const [busy, setBusy] = useState<string | null>(null)
  const [problems, setProblems] = useState<string[]>([])
  const before = useRef(Promise.resolve())
  const open = useRef(false)
  useEffect(() => {
    open.current = true
    return () => void (open.current = false)
  }, [])

  const put = useCallback(
    async (files: File[], around: { x: number; y: number }, session: AbortSignal) => {
      const wasOn = document.activeElement
      const failed = new Set<string>()
      let last: string | undefined
      for (const file of files) {
        if (session.aborted) return
        if (!hasRoom(sync.snapshot().items.values(), { elements: 1, connections: 0 })) {
          failed.add(t('errors.board.full'))
          break
        }
        setBusy(t('boards.canvas.images.uploading', { name: file.name }))
        const id = crypto.randomUUID()
        try {
          const { jpeg, ...box } = await asBoardPicture(file)
          if (session.aborted) return
          const item = newItem(sync.snapshot().items, id, 'image', around, true, box)
          await stored(sync, extras, item, jpeg, session)
          last = id
        } catch (error) {
          if (session.aborted) return
          const why =
            error instanceof NotAPicture
              ? t('boards.canvas.images.unreadable')
              : errorMessage(t, error)
          failed.add(t('boards.canvas.images.failed', { name: file.name, why }))
        }
      }
      setBusy(null)
      if (open.current) setProblems((old) => [...new Set([...old, ...failed])])
      else for (const text of failed) notify({ text, tone: 'error' })
      // Chosen only for who waited: never away from what she writes or does meanwhile.
      const on = document.activeElement
      if (last && (on === wasOn || on === document.body) && !on?.closest(WRITING)) made(last)
    },
    [extras, made, sync, t],
  )
  const add = useCallback(
    (files: File[], around: { x: number; y: number }) => {
      const session = whileSignedIn()
      setProblems([])
      before.current = before.current.then(() => put(files, around, session))
    },
    [put],
  )
  const said = [...problems, ...(busy ? [busy] : [])].join(' ') || null
  return { add, said, forget: useCallback(() => setProblems([]), []) }
}

async function stored(
  sync: BoardSync,
  extras: Extras,
  item: NewItem,
  jpeg: Blob,
  session: AbortSignal,
) {
  const send = async () => sync.take((await extras.upload(item, jpeg)).items)
  try {
    await send()
  } catch (error) {
    if (!unanswered(error)) throw error
    await confirmSignedIn()
    if (session.aborted) throw error
    // Maybe it is there and only the answer was lost: under the same id it is refused.
    await send().catch((again: unknown) => {
      if (!isThere(again)) throw again
      return sync.pull()
    })
  }
}

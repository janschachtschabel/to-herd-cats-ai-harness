import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { NotAPicture } from '@/features/profile/presentation/picture'
import { errorMessage } from '@/lib/errors'
import { whileSignedIn } from '@/lib/signedIn'
import { newItem } from './actions'
import { isThere, unanswered, type Extras } from './extras'
import type { NewItem } from './items'
import { asBoardPicture } from './picture'
import type { BoardSync } from './sync'

/** Puts pictures on the board, one after the other; each shows once it is stored. */
export function useImages(
  sync: BoardSync,
  extras: Extras,
  {
    room,
    say,
    made,
  }: {
    room: (elements: number, connections: number) => boolean
    say: (text: string | null) => void
    made: (id: string) => void
  },
) {
  const { t } = useTranslation()
  return useCallback(
    async (files: File[], around: { x: number; y: number }) => {
      const session = whileSignedIn()
      const problems = new Set<string>()
      for (const file of files) {
        if (session.aborted || !room(1, 0)) return
        say(t('boards.canvas.images.uploading', { name: file.name }))
        const id = crypto.randomUUID()
        try {
          const { jpeg, ...box } = await asBoardPicture(file)
          if (session.aborted) return
          await stored(
            sync,
            extras,
            newItem(sync.snapshot().items, id, 'image', around, true, box),
            jpeg,
          )
          made(id)
        } catch (error) {
          const why =
            error instanceof NotAPicture
              ? t('boards.canvas.images.unreadable')
              : errorMessage(t, error)
          problems.add(t('boards.canvas.images.failed', { name: file.name, why }))
        }
      }
      say([...problems].join(' ') || null)
    },
    [extras, made, room, say, sync, t],
  )
}

async function stored(sync: BoardSync, extras: Extras, item: NewItem, jpeg: Blob) {
  const send = async () => sync.take((await extras.upload(item, jpeg)).items)
  try {
    await send()
  } catch (error) {
    if (!unanswered(error)) throw error
    // Maybe it is there and only the answer was lost: under the same id it is refused.
    await send().catch((again: unknown) => {
      if (!isThere(again)) throw again
      return sync.pull()
    })
  }
}

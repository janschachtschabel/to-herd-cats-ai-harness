import { useMe } from '@/features/auth/queries'
import type { ComposerExtra } from '@/features/messaging/conversation/Composer'
import { isOwnPersonal } from '@/features/spaces/display'
import { useSidebarSpaces } from '@/features/spaces/queries'
import { FileList, PickFiles } from './ChatFiles'
import { withFiles } from './message'
import { useReadings } from './reading'
import { useChatFiles } from './store'

/** Documents for the chat: they go into one's own space (where only oneself sees them)
 *  and are read by the AI from there, like every other file. */
export function useComposerFiles(chatId: string, enabled: boolean): ComposerExtra | undefined {
  const me = useMe()
  const own = useSidebarSpaces().items.find((space) => isOwnPersonal(space, me?.user.id))
  const { files, add, remove, clear } = useChatFiles(chatId, own?.id)
  const { readings, waiting } = useReadings(files)
  if (!enabled || !own) return undefined
  return {
    action: <PickFiles onPick={add} />,
    above: files.length > 0 && <FileList files={files} readings={readings} onRemove={remove} />,
    onFiles: add,
    ready: files.some((file) => file.attachment),
    waiting,
    bodyOf: (text) => withFiles(text, files),
    onSent: clear,
  }
}

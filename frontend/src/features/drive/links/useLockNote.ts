import { useSpaces } from '@/features/spaces/queries'
import type { DriveLink } from '../queries'

/** What is said about the lock for AI before a file is taken over or copied: the file is
 *  locked, its link's space lets no AI read (the server locks what is made of it, in
 *  whatever space, review M5 MB5-4), or it may turn out to be locked. The key under
 *  `drive.takeover` and `drive.copy`. */
export function useLockNote(link: DriveLink): 'willLock' | 'willLockSpace' | 'mayLock' {
  const space = useSpaces().items.find((item) => item.id === link.space_id)
  if (link.no_ai || link.locked_elsewhere) return 'willLock'
  return space?.ai_policy === 'none' ? 'willLockSpace' : 'mayLock'
}

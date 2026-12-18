import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'

/** When a load this page watched ends (done or failed), everything the page holds is
 *  read again: the sidebar's spaces and channels, lists and counts were read before
 *  „Team Nord“ and its content existed. A load that had ended before the page opened
 *  reloads nothing. */
export function useReloadAfterLoad(state: string | undefined) {
  const queryClient = useQueryClient()
  const seenRunning = useRef(false)
  useEffect(() => {
    if (state === 'running') {
      seenRunning.current = true
      return
    }
    if (!seenRunning.current || state === undefined) return
    seenRunning.current = false
    void queryClient.invalidateQueries()
  }, [state, queryClient])
}

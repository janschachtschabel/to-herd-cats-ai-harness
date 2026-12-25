import { useEffect, useState } from 'react'
import { UNREACHABLE_AFTER_MS } from './unreachableAfter'

/** Whether the live session is still not there after a while of `waiting`; false again
 *  as soon as the waiting ends. The connection goes on trying by itself. */
export function useUnreachable(waiting: boolean): boolean {
  const [late, setLate] = useState(false)
  useEffect(() => {
    if (!waiting) return
    const timer = setTimeout(() => setLate(true), UNREACHABLE_AFTER_MS)
    return () => {
      clearTimeout(timer)
      setLate(false)
    }
  }, [waiting])
  return waiting && late
}

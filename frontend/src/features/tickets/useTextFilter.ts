import { useEffect, useRef, useState } from 'react'
import { useDebouncedValue } from '@/lib/useDebouncedValue'

/** The longest text the server searches for. */
export const MAX_TEXT = 200

/** A text field whose words stand in the address (`q`): what one types goes there once it
 *  rests. An address that changed from elsewhere (a reset, the browser's "back") wins over
 *  the text in the field; one's own typing arriving there does not. */
export function useTextFilter(stored: string | undefined, onText: (q: string | undefined) => void) {
  const [text, setText] = useState(stored ?? '')
  const q = useDebouncedValue(text.trim(), 300)
  const [known, setKnown] = useState(stored)
  if (stored !== known) {
    setKnown(stored)
    if ((stored ?? '') !== q) setText(stored ?? '')
  }
  const latest = useRef({ stored, onText })
  useEffect(() => {
    latest.current = { stored, onText }
  })
  useEffect(() => {
    if ((latest.current.stored ?? '') !== q) latest.current.onText(q || undefined)
  }, [q])
  return [text, setText] as const
}

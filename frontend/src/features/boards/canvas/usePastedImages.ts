import { useEffect, useEffectEvent } from 'react'

/** Where one writes or answers a question. */
export const WRITING =
  'input, textarea, [contenteditable="true"], [role="dialog"], [role="alertdialog"]'

/** The pictures among what was pasted. */
const picturesIn = (data: DataTransfer | null) =>
  [...(data?.files ?? [])].filter((file) => file.type.startsWith('image/'))

/** Pictures pasted while the board is open, but never those meant for a field. */
export function usePastedImages(active: boolean, onPictures: (files: File[]) => void) {
  const onPaste = useEffectEvent((event: ClipboardEvent) => {
    const pictures = picturesIn(event.clipboardData)
    if (pictures.length === 0 || (event.target as Element).closest?.(WRITING)) return
    event.preventDefault()
    onPictures(pictures)
  })
  useEffect(() => {
    if (!active) return
    const listen = (event: ClipboardEvent) => onPaste(event)
    window.addEventListener('paste', listen)
    return () => window.removeEventListener('paste', listen)
  }, [active])
}

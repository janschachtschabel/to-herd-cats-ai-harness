import type { DragEvent } from 'react'

/** Files may land anywhere on the chat; without this the browser would open them and leave. */
export function fileDrop(onFiles: ((files: File[]) => void) | undefined) {
  const take = (event: DragEvent) => {
    if (!event.dataTransfer.types.includes('Files')) return
    event.preventDefault()
    if (event.type === 'drop') onFiles?.([...event.dataTransfer.files])
  }
  return { onDragOver: take, onDrop: take }
}

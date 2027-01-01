import type { FitViewOptions } from '@xyflow/react'
import { BoardConnection } from './BoardConnection'
import { Frame, Words } from './BoardNodes'
import { Picture, Sticker } from './SignNodes'

// One object each for good: the canvas draws everything anew when they change.
export const nodeTypes = {
  note: Words,
  text: Words,
  frame: Frame,
  sticker: Sticker,
  image: Picture,
}
export const edgeTypes = { connection: BoardConnection }

/** Seeing the whole board beside the bars over it, without blowing a single note up. */
export const FIT = {
  padding: { top: '64px', bottom: '76px', x: '32px' },
  maxZoom: 1,
} satisfies FitViewOptions

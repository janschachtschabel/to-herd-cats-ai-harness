import { NotAPicture } from '@/features/profile/presentation/picture'
import { LEAST } from './actions'

/** What is stored: enough for a whole screen, and below the server's limits
 *  (`backend/app/modules/boards/images.py`). */
const MOST_PIXELS = 1_600
const MOST_BYTES = 1024 * 1024
/** How large a new picture lies on the board. */
const SIDE = 480

const scaled = (width: number, height: number, most: number) => {
  const by = Math.min(1, most / Math.max(width, height))
  return { w: Math.max(1, Math.round(width * by)), h: Math.max(1, Math.round(height * by)) }
}

/** Its box on the board: as large as it is, up to a side of 480; a very narrow one as wide
 *  as one can still take hold of. */
export function boxOf(width: number, height: number) {
  const { w, h } = scaled(width, height, SIDE)
  return { w: Math.max(w, LEAST), h: Math.max(h, LEAST) }
}

/** The picture as a JPEG drawn anew in the browser, so nothing but its pixels leaves the
 *  device: smaller and plainer until it fits. */
export async function asBoardPicture(file: Blob) {
  const image = await createImageBitmap(file).catch(() => {
    throw new NotAPicture()
  })
  try {
    for (const [most, quality] of TRIES) {
      const { w, h } = scaled(image.width, image.height, most)
      const jpeg = await drawn(image, w, h, quality)
      if (jpeg.size <= MOST_BYTES) return { jpeg, ...boxOf(image.width, image.height) }
    }
    throw new NotAPicture()
  } finally {
    image.close()
  }
}

const TRIES = [
  [MOST_PIXELS, 0.85],
  [MOST_PIXELS, 0.65],
  [1_100, 0.65],
  [800, 0.5],
] as const

async function drawn(image: ImageBitmap, width: number, height: number, quality: number) {
  const canvas = document.createElement('canvas')
  Object.assign(canvas, { width, height })
  const context = canvas.getContext('2d')
  if (!context) throw new NotAPicture()
  context.fillStyle = '#fff' // JPEG has no transparency
  context.fillRect(0, 0, width, height)
  context.imageSmoothingQuality = 'high'
  context.drawImage(image, 0, 0, width, height)
  const jpeg = await new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/jpeg', quality))
  if (!jpeg) throw new NotAPicture()
  return jpeg
}

/** The picture as it is stored: a square JPEG cut from the middle of what was chosen.
 *  Drawn anew in the browser, so nothing but its pixels leaves the device. */
export const PICTURE_PIXELS = 256

/** The largest square in the middle of a picture `width` × `height`. */
export function middleSquare(width: number, height: number) {
  const side = Math.min(width, height)
  return { x: Math.floor((width - side) / 2), y: Math.floor((height - side) / 2), side }
}

/** Thrown for a file the browser cannot show as a picture. */
export class NotAPicture extends Error {}

export async function asPicture(file: Blob): Promise<Blob> {
  const image = await createImageBitmap(file).catch(() => {
    throw new NotAPicture()
  })
  try {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = PICTURE_PIXELS
    const context = canvas.getContext('2d')
    if (!context) throw new NotAPicture()
    context.fillStyle = '#fff' // JPEG has no transparency
    context.fillRect(0, 0, PICTURE_PIXELS, PICTURE_PIXELS)
    context.imageSmoothingQuality = 'high'
    const { x, y, side } = middleSquare(image.width, image.height)
    context.drawImage(image, x, y, side, side, 0, 0, PICTURE_PIXELS, PICTURE_PIXELS)
    const jpeg = await new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/jpeg', 0.88))
    if (!jpeg) throw new NotAPicture()
    return jpeg
  } finally {
    image.close()
  }
}

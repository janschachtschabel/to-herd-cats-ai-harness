let entering: Promise<unknown> = Promise.resolve()
let shown = 0

/** The whole screen for the frames, where the browser gives it; asked for while the press
 *  that began it still counts. */
export function fillScreen() {
  // The page's own element: menus and hints open beside the frames, not within them.
  const asked = document.documentElement.requestFullscreen?.()
  entering = Promise.resolve(asked).catch(() => undefined)
}

/** Held while frames are shown. Once let go the screen is given back, also when the browser
 *  was still on its way there. */
export function holdScreen(): () => void {
  shown += 1
  return () => {
    shown -= 1
    void entering.then(() => {
      if (shown === 0 && document.fullscreenElement)
        return document.exitFullscreen().catch(() => undefined)
    })
  }
}

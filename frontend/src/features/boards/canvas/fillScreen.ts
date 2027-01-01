/** The whole screen for the frames, where the browser gives it; asked for while the press
 *  that began it still counts. */
export function fillScreen() {
  // The page's own element: menus and hints open beside the frames, not within them.
  void document.documentElement.requestFullscreen?.().catch(() => undefined)
}

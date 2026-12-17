import { afterEach, describe, expect, it, vi } from 'vitest'

import { returnFocus } from './focus'

afterEach(() => {
  document.body.innerHTML = ''
})

/** Re-check RC-G2: the fallback heading takes the focus without scrolling the page
 *  to its top, so a mouse user deleting rows low in a list stays where she was. */
describe('returnFocus', () => {
  it('focuses the fallback without scrolling when the opener is gone', () => {
    document.body.innerHTML = '<main><h1 tabindex="-1">Seite</h1></main>'
    const heading = document.querySelector('h1') as HTMLElement
    const focus = vi.spyOn(heading, 'focus')
    returnFocus(null, () => heading)
    expect(focus).toHaveBeenCalledWith({ preventScroll: true })
  })

  it('focuses the fallback without scrolling when the opener leaves afterwards', async () => {
    document.body.innerHTML = '<main><h1 tabindex="-1">Seite</h1><button>Löschen</button></main>'
    const heading = document.querySelector('h1') as HTMLElement
    const opener = document.querySelector('button') as HTMLElement
    const focus = vi.spyOn(heading, 'focus')
    returnFocus(opener, () => heading)
    opener.remove()
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(focus).toHaveBeenCalledWith({ preventScroll: true })
  })
})

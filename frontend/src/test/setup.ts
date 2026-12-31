import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach, vi } from 'vitest'
import i18n from '@/lib/i18n'
import { clearNotices } from '@/lib/notify'
import '@/lib/schemas'
import { noteSignedIn } from '@/lib/signedIn'

afterEach(() => {
  cleanup()
  noteSignedIn(null) // the next test may sign somebody else in
  clearNotices()
  vi.restoreAllMocks()
  localStorage.clear()
  document.documentElement.className = ''
  void i18n.changeLanguage('de')
})

// next-themes reads the system preference.
if (!window.matchMedia) {
  window.matchMedia = (query: string) =>
    ({
      matches: false,
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => false,
    }) as MediaQueryList
}

// Radix menus use pointer capture and scrolling, which jsdom lacks.
const proto = Element.prototype as unknown as Record<string, unknown>
proto.hasPointerCapture ??= () => false
proto.setPointerCapture ??= () => {}
proto.releasePointerCapture ??= () => {}
proto.scrollIntoView ??= () => {}
if (typeof globalThis.ResizeObserver === 'undefined') {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as unknown as typeof ResizeObserver
}

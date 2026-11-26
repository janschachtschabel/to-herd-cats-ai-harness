import { act, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, test, vi } from 'vitest'
import { useHiddenOverlays } from '../overlays/kinds'
import { useHiddenCalendars } from '../visibility'

// Module review M10a, finding M10a-C-7: the two view settings kept in the browser are
// siblings (`visibility.ts` says „like hidden calendars“ of `overlays/kinds.ts`), but
// only the overlays survive a browser that refuses to store (storage full or switched
// off): hiding a calendar throws inside React's state update.
afterEach(() => vi.restoreAllMocks())

function refuseStorage() {
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new DOMException('The quota has been exceeded.', 'QuotaExceededError')
  })
}

describe('M10a-C-7: view settings in a browser that stores nothing', () => {
  test('an overlay kind is switched off for this page', () => {
    refuseStorage()
    const { result } = renderHook(() => useHiddenOverlays())
    act(() => result.current.toggle('tickets'))
    expect(result.current.hidden.has('tickets')).toBe(true)
  })

  test('a calendar is hidden for this page', () => {
    refuseStorage()
    const { result } = renderHook(() => useHiddenCalendars())
    expect(() => act(() => result.current.toggle('cal-1'))).not.toThrow()
    expect(result.current.hidden.has('cal-1')).toBe(true)
  })
})

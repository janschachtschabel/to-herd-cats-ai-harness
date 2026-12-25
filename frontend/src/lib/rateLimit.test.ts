import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from './api'
import { onceAdmitted } from './rateLimit'

const limited = (retryAfter: number | null) =>
  new ApiError('rate.limited', 429, undefined, null, null, retryAfter)

beforeEach(() => void vi.useFakeTimers())
afterEach(() => void vi.useRealTimers())

describe('onceAdmitted', () => {
  it('waits as long as the answer says and sends the same again', async () => {
    const send = vi.fn<() => Promise<string>>().mockRejectedValueOnce(limited(59))
    send.mockResolvedValueOnce('stored')
    const onWait = vi.fn()
    const sent = onceAdmitted(send, { onWait })
    await vi.advanceTimersByTimeAsync(58_000)
    expect(send).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(1_000)
    expect(await sent).toBe('stored')
    expect(onWait).toHaveBeenCalledTimes(1)
  })

  it('throws any other refusal at once', async () => {
    const refused = new ApiError('mail.limited', 429)
    const send = vi.fn(() => Promise.reject(refused))
    await expect(onceAdmitted(send)).rejects.toBe(refused)
    expect(send).toHaveBeenCalledTimes(1)
  })

  it('can be stopped while it waits, and does not wait for ever', async () => {
    const stop = new AbortController()
    const send = vi.fn(() => Promise.reject(limited(null)))
    const stopped = expect(onceAdmitted(send, { signal: stop.signal })).rejects.toThrow()
    await vi.advanceTimersByTimeAsync(1_000)
    stop.abort()
    await stopped
    expect(send).toHaveBeenCalledTimes(1)
    const given = expect(onceAdmitted(send)).rejects.toThrow()
    await vi.runAllTimersAsync()
    await given
    expect(send).toHaveBeenCalledTimes(12)
  })
})

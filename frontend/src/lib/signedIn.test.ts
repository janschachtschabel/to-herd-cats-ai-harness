import { afterEach, describe, expect, test, vi } from 'vitest'
import { api, type ApiError } from './api'
import {
  forgetWithPerson,
  noteSignedIn,
  noteSignedOut,
  onSignedInElsewhere,
  whileSignedIn,
} from './signedIn'

const NAME = 'herd.signedIn'
/** Another tab of this browser. */
const other = new BroadcastChannel(NAME)
const signsIn = (id: string) => {
  localStorage.setItem(NAME, id)
  other.postMessage(id)
}

const elsewhere = vi.fn(() => Promise.resolve())

function answering() {
  const fetched = vi.fn((_: Request) => Promise.resolve(new Response(null, { status: 204 })))
  vi.stubGlobal('fetch', fetched)
  return fetched
}

const touch = () => api.POST('/api/auth/me/touch')
const refused = (error: unknown) => (error as ApiError).code

afterEach(() => {
  onSignedInElsewhere(null)
  elsewhere.mockClear()
  vi.unstubAllGlobals()
})

describe('a change of the person signed in, across tabs', () => {
  test('is heard from another tab at once', async () => {
    onSignedInElsewhere(elsewhere)
    noteSignedIn('ben')
    signsIn('ben') // his second tab: nothing changes
    signsIn('eva')
    await vi.waitFor(() => expect(elsewhere).toHaveBeenCalledWith('eva', false))
    signsIn('')
    await vi.waitFor(() => expect(elsewhere).toHaveBeenCalledWith(null, false))
    expect(elsewhere).toHaveBeenCalledTimes(2)
  })

  test('is told to them: a sign-in and signing out, not a session that ended', async () => {
    const heard: unknown[] = []
    const listen = ({ data }: MessageEvent) => heard.push(data)
    other.addEventListener('message', listen)
    noteSignedIn('ben')
    noteSignedIn(null)
    noteSignedIn('eva')
    noteSignedOut()
    await vi.waitFor(() => expect(heard).toEqual(['ben', 'eva', '']))
    other.removeEventListener('message', listen)
  })

  test('a tab that slept through it stores nothing in the next person’s session', async () => {
    onSignedInElsewhere(elsewhere)
    const fetched = answering()
    noteSignedIn('ben')
    await touch()
    localStorage.setItem(NAME, 'eva') // no message came
    await expect(touch()).rejects.toSatisfy((e) => refused(e) === 'auth.person_changed')
    expect(fetched).toHaveBeenCalledTimes(1)
    expect(elsewhere).toHaveBeenCalledWith('eva', false)
    // Nor once his page knows of nobody, as long as it still stands.
    noteSignedIn(null)
    await expect(touch()).rejects.toSatisfy((e) => refused(e) === 'auth.person_changed')
  })

  test('whoever signs in here may, whoever was signed in before', async () => {
    const fetched = answering()
    noteSignedIn('ben')
    noteSignedIn(null)
    localStorage.setItem(NAME, 'eva')
    await api.POST('/api/auth/login', { body: { email: 'a@b.example', password: 'x' } })
    expect(fetched).toHaveBeenCalledTimes(1)
    noteSignedIn('mia')
    await touch()
    expect(fetched).toHaveBeenCalledTimes(2)
  })

  test('learnt from the server, the page is left before the tab is the next person’s', () => {
    onSignedInElsewhere(elsewhere)
    const forgotten = vi.fn()
    forgetWithPerson(forgotten)
    noteSignedIn('ben')
    forgotten.mockClear()
    const his = whileSignedIn()
    noteSignedIn('eva')
    noteSignedIn('eva') // told again by the same answer
    expect(his.aborted).toBe(true)
    expect(elsewhere).toHaveBeenCalledExactlyOnceWith('eva', false)
    expect(forgotten).not.toHaveBeenCalled()
    noteSignedIn(null) // left
    noteSignedIn('eva') // asked anew
    expect(forgotten).toHaveBeenCalledOnce()
  })
})

import { act, screen, waitFor } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Me } from '@/lib/api'
import { makeMe, makeSpace, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const other = new BroadcastChannel('herd.signedIn')
const tell = (id: string) =>
  act(async () => {
    localStorage.setItem('herd.signedIn', id)
    other.postMessage(id)
    await new Promise((resolve) => setTimeout(resolve, 20))
  })

const BEN = makeMe(['space.create'], { id: 'ben', name: 'Ben Berg' })
const EVA = makeMe(['space.create'], { id: 'eva', name: 'Eva Engel' })

/** Ben's tab with a new space half filled in. */
async function bensForm() {
  let me: Me | { status: number } = BEN
  const api = mockApi({
    ...shellRoutes(BEN, [makeSpace({ name: 'Handbuch' })]),
    'GET /api/auth/me': () => me,
    'GET /api/setup/status': { open: false },
    'GET /api/auth/providers': page([]),
  })
  const app = await renderApp('/spaces')
  await app.user.click(await screen.findByRole('button', { name: 'Bereich anlegen' }))
  await app.user.type(await screen.findByLabelText('Name'), 'Bens Entwurf')
  return { ...app, api, session: (now: typeof me) => void (me = now) }
}

describe('another tab of the same browser', () => {
  test('somebody else signed in there: his form is gone, the tab is hers', async () => {
    const tab = await bensForm()
    tab.session(EVA)
    await tell('eva')
    expect(await screen.findByRole('button', { name: /Eva Engel/ })).toBeInTheDocument()
    expect(tab.router.state.location.pathname).toBe('/spaces')
    expect(screen.queryByDisplayValue('Bens Entwurf')).toBeNull()
    expect(tab.api.calls.filter((c) => c.method !== 'GET')).toEqual([])
  })

  test('he signed out there: the sign-in stands here, and follows whoever comes', async () => {
    const tab = await bensForm()
    tab.session({ status: 401 })
    await tell('')
    expect(await screen.findByLabelText('E-Mail-Adresse')).toBeInTheDocument()
    expect(screen.queryByDisplayValue('Bens Entwurf')).toBeNull()
    tab.session(EVA)
    await tell('eva')
    await waitFor(() => expect(tab.router.state.location.pathname).toBe('/spaces'))
    expect(await screen.findByRole('button', { name: /Eva Engel/ })).toBeInTheDocument()
  })

  test('his own second tab changes nothing', async () => {
    await bensForm()
    await tell('ben')
    expect(screen.getByDisplayValue('Bens Entwurf')).toBeInTheDocument()
  })
})

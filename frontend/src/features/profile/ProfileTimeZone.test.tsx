import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Me } from '@/lib/api'
import { apiError, type Call, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

const TOTP_OFF = { enabled_at: null, recovery_codes_left: 0, unavailable: null }

/** The profile's API: PATCH answers with the new `me` (409 for a stale version). */
function profileApi(me: Me, patch?: (call: Call) => unknown) {
  let current = me
  const api = mockApi({
    'GET /api/auth/me': () => current,
    'GET /api/auth/me/totp': TOTP_OFF,
    'GET /api/auth/me/sessions': page([]),
    'GET /api/spaces': page([]),
    'PATCH /api/auth/me': (call: Call) => {
      if (patch) return patch(call)
      const body = call.body as { time_zone?: string | null; version: number }
      if (body.version !== current.user.version) return apiError(409, 'users.version_conflict')
      current = { ...current, user: { ...current.user, ...body, version: body.version + 1 } }
      return current
    },
  })
  return {
    api,
    current: () => current,
    elsewhere: (version: number) => {
      current = { ...current, user: { ...current.user, version } }
    },
  }
}

describe('the time zone in the profile', () => {
  test('shows that none is set and stores the one chosen', async () => {
    const { api } = profileApi(makeMe(['space.create'], { time_zone: null }))
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    expect(select).toHaveValue('')
    expect(within(select).getByRole('option', { name: 'Nicht festgelegt' })).toBeInTheDocument()
    expect(
      screen.getByText(/Arbeitszeiten der Terminsuche und ganztägige Termine/),
    ).toBeInTheDocument()
    await user.selectOptions(select, 'Europe/Berlin')
    await waitFor(() =>
      expect(api.find('PATCH', '/api/auth/me')[0]?.body).toEqual({
        time_zone: 'Europe/Berlin',
        version: 1,
      }),
    )
    await waitFor(() => expect(screen.getByLabelText('Zeitzone')).toHaveValue('Europe/Berlin'))
  })

  test('a zone the browser does not list is still shown, and „not set“ clears it', async () => {
    const { api } = profileApi(makeMe(['space.create'], { time_zone: 'Atlantis/Unlisted' }))
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    expect(select).toHaveValue('Atlantis/Unlisted')
    await user.selectOptions(select, '')
    await waitFor(() =>
      expect(api.find('PATCH', '/api/auth/me')[0]?.body).toEqual({ time_zone: null, version: 1 }),
    )
  })

  test('a version changed elsewhere is read again and the zone stored once more', async () => {
    const profile = profileApi(makeMe(['space.create'], { time_zone: null }))
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    profile.elsewhere(4) // another tab
    await user.selectOptions(select, 'Asia/Tokyo')
    await waitFor(() => expect(profile.current().user.time_zone).toBe('Asia/Tokyo'))
    expect(profile.api.find('PATCH', '/api/auth/me').map((c) => c.body)).toEqual([
      { time_zone: 'Asia/Tokyo', version: 1 },
      { time_zone: 'Asia/Tokyo', version: 4 },
    ])
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  test('if the zone cannot be stored, the person is told and the old one stays', async () => {
    profileApi(makeMe(['space.create'], { time_zone: 'Europe/Berlin' }), () =>
      apiError(422, 'users.invalid_time_zone'),
    )
    const { user } = await renderApp('/profile')
    const select = await screen.findByLabelText('Zeitzone')
    await user.selectOptions(select, 'Asia/Tokyo')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Die Zeitzone wurde nicht gespeichert.')
    expect(alert).toHaveTextContent('Diese Zeitzone kennt der Server nicht.')
    expect(screen.getByLabelText('Zeitzone')).toHaveValue('Europe/Berlin')
    await user.click(within(alert).getByRole('button', { name: 'Schließen' }))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})

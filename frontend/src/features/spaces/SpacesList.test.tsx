import { screen, within } from '@testing-library/react'
import { beforeAll, describe, expect, test } from 'vitest'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

describe('spaces', () => {
  // The routes these tests visit are lazy chunks. A route's first visit in a file waits for
  // vitest to transform its module tree, which on a busy machine took longer than a
  // `findBy…`'s second (the space's wiki home renders through Suspense, after the router is
  // idle) and the test's five seconds. Transform them once here, under the hook's own time.
  beforeAll(async () => {
    await Promise.all([
      import('@/features/spaces/SpacesPage'),
      import('@/features/spaces/SpacePage'),
      import('@/features/wiki/WikiLayout'),
      import('@/features/wiki/WikiHome'),
    ])
  }, 60_000)

  test('the list groups spaces by kind and loads more on request', async () => {
    const me = makeMe(['space.create'])
    const api = mockApi({
      'GET /api/auth/me': me,
      'GET /api/spaces': (call) =>
        call.query.get('cursor') === 'next'
          ? page([makeSpace({ kind: 'team', name: 'Später geladen' })])
          : page(
              [
                makeSpace({ kind: 'team', name: 'Team Dienste', my_role: 'editor' }),
                makeSpace({ kind: 'open', name: 'Handbuch', my_role: 'viewer' }),
                makeSpace({ kind: 'personal', name: 'Mia', owner_user_id: me.user.id }),
              ],
              'next',
            ),
    })
    const { user } = await renderApp('/spaces')
    const main = screen.getByRole('main')
    const headings = within(main)
      .getAllByRole('heading', { level: 2 })
      .map((h) => h.textContent)
    expect(headings).toEqual(['Offene Bereiche', 'Team-Bereiche', 'Persönliche Bereiche'])
    expect(within(main).getByRole('link', { name: /Mein Bereich/ })).toBeInTheDocument()
    expect(within(main).getByRole('link', { name: /Team Dienste.*Autor/ })).toBeInTheDocument()

    await user.click(within(main).getByRole('button', { name: 'Mehr laden' }))
    expect(await within(main).findByText('Später geladen')).toBeInTheDocument()
    expect(api.find('GET', '/api/spaces').at(-1)?.query.get('cursor')).toBe('next')
    expect(within(main).queryByRole('button', { name: 'Mehr laden' })).not.toBeInTheDocument()
  })

  test('without space.create there is no create button; an empty list says so', async () => {
    mockApi({ 'GET /api/auth/me': makeMe([]), 'GET /api/spaces': page([]) })
    await renderApp('/spaces')
    expect(await screen.findByText('Noch keine Bereiche.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Bereich anlegen' })).not.toBeInTheDocument()
  })

  test('an unknown space shows the error with its trace id', async () => {
    mockApi({
      'GET /api/auth/me': makeMe([]),
      'GET /api/spaces': page([]),
      'GET /api/spaces/:id': apiError(404, 'space.not_found'),
    })
    await renderApp('/spaces/nope')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Diesen Bereich gibt es nicht.')
    expect(alert).toHaveTextContent('Trace-ID 4bf92f3577b34da6a3ce929d0e0e4736')
  })
})

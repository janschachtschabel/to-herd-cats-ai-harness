import { screen, within } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { ALL_ABILITIES, makeAutomation } from '@/test/automations'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

vi.mock('@/features/automations/zoned', async (original) => ({
  ...(await original<typeof import('./zoned')>()),
  viewerZone: () => 'Europe/Berlin',
}))

const me = makeMe(['directory.read', 'ai.use'])

function detailApi(
  automation: ReturnType<typeof makeAutomation>,
  extra: Record<string, unknown> = {},
) {
  return mockApi({
    ...shellRoutes(me),
    [`GET /api/automations/${automation.id}`]: automation,
    [`GET /api/automations/${automation.id}/firings`]: page([]),
    ...(extra as Record<string, object>),
  })
}

describe('one automation', () => {
  test('paused because its owner may not run it: a manager takes it over, told what it means', async () => {
    const automation = makeAutomation({
      state: 'paused',
      paused_reason: 'owner',
      version: 6,
      abilities: {
        edit: false,
        pause: false,
        resume: false,
        delete: true,
        run: false,
        take_over: true,
      },
    })
    const taken = {
      ...automation,
      state: 'active' as const,
      paused_reason: null,
      version: 7,
      owner: { id: me.user.id, name: me.user.name },
      abilities: ALL_ABILITIES,
    }
    let current = automation
    const api = detailApi(automation, {
      [`GET /api/automations/${automation.id}`]: () => current,
      [`POST /api/automations/${automation.id}/take-over`]: () => {
        current = taken
        return taken
      },
    })
    const { user } = await renderApp(`/automations/${automation.id}`)
    expect(
      await screen.findByText(
        /Wer diese Aufgabe besitzt, darf sie nicht mehr ausführen; fortsetzen geht deshalb nicht/,
      ),
    ).toBeInTheDocument()
    const actions = screen.getByRole('group', { name: 'Aktionen' })
    expect(
      within(actions)
        .getAllByRole('button')
        .map((b) => b.textContent),
    ).toEqual(['Übernehmen', 'Löschen'])
    await user.click(within(actions).getByRole('button', { name: 'Übernehmen' }))
    const dialog = await screen.findByRole('alertdialog', { name: 'Aufgabe übernehmen?' })
    expect(
      within(dialog).getByText(/gehört dann dir: Sie läuft mit deinen Rechten/),
    ).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Übernehmen' }))
    expect(await screen.findByText('Aktiv')).toBeInTheDocument()
    expect(api.find('POST', `/api/automations/${automation.id}/take-over`)[0]?.body).toEqual({
      version: 6,
    })
  })

  test('a resume refused because the owner may no longer run it says why', async () => {
    const automation = makeAutomation({
      state: 'paused',
      paused_reason: 'manual',
      abilities: { ...ALL_ABILITIES, pause: false, resume: true },
    })
    detailApi(automation, {
      [`POST /api/automations/${automation.id}/resume`]: apiError(409, 'automation.owner_unable'),
    })
    const { user } = await renderApp(`/automations/${automation.id}`)
    await user.click(await screen.findByRole('button', { name: 'Fortsetzen' }))
    expect(
      await screen.findByText(
        'Wer diese Aufgabe besitzt, darf sie nicht mehr ausführen. Wer sie selbst anlegen dürfte, kann sie übernehmen.',
      ),
    ).toBeInTheDocument()
  })

  test('paused as its agent no longer reads the space: says so, and what helps', async () => {
    const automation = makeAutomation({
      kind: 'event',
      event_type: 'page.changed',
      state: 'paused',
      paused_reason: 'owner',
      agent_lost_space: true,
      watch_space: { id: 's-1', name: 'Redaktion' },
      abilities: { ...ALL_ABILITIES, pause: false },
    })
    detailApi(automation)
    await renderApp(`/automations/${automation.id}`)
    expect(
      await screen.findByText('Angehalten: Der Agent liest den beobachteten Bereich nicht mehr'),
    ).toBeInTheDocument()
    expect(screen.getByText(/Fortsetzen geht erst, wenn der Agent/)).toBeInTheDocument()
    expect(screen.queryByText(/darf sie nicht mehr ausführen/)).toBeNull()
  })
})

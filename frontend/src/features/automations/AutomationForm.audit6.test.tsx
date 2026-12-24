import { screen, waitFor, within } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { makeAutomation } from '@/test/automations'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

vi.mock('@/features/automations/zoned', async (original) => ({
  ...(await original<typeof import('./zoned')>()),
  viewerZone: () => 'Europe/Berlin',
}))

// Audit 6, AU6-2: only the instruction was typed; the schedule changed elsewhere
// meanwhile. After „Aktuelle Fassung laden“ the old schedule must not go out again.
test('AU6-2 a reload after a 409 never sends back a schedule nobody touched here', async () => {
  const automation = makeAutomation({
    version: 2,
    instruction: 'Alt',
    kind: 'recurring',
    cron: '30 8 * * 1-5',
    time_zone: 'Europe/Berlin',
  })
  const path = `/api/automations/${automation.id}`
  let current = automation
  const api = mockApi({
    ...shellRoutes(makeMe(['directory.read', 'ai.use'])),
    [`GET ${path}`]: () => current,
    [`GET ${path}/firings`]: page([]),
    'POST /api/automations/preview': { terms: ['2026-11-16T07:30:00Z'] },
    [`PATCH ${path}`]: (call: { body: { version: number } }) =>
      call.body.version === 2
        ? apiError(409, 'automation.version_conflict', 'stale', { current_version: 3 })
        : { ...current, version: 4, instruction: 'Neu' },
  })
  const { user } = await renderApp(`/automations/${automation.id}`)
  await user.click(await screen.findByRole('button', { name: 'Bearbeiten' }))
  const dialog = await screen.findByRole('dialog', { name: 'Aufgabe bearbeiten' })
  const text = within(dialog).getByRole('textbox', { name: 'Auftrag' })
  await user.clear(text)
  await user.type(text, 'Neu')
  current = { ...automation, version: 3, cron: '0 6 * * 1-5' }
  await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
  await user.click(await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' }))
  await waitFor(() => expect(within(dialog).queryByRole('alert')).toBeNull())
  await user.click(within(dialog).getByRole('button', { name: 'Speichern' }))
  await waitFor(() => expect(api.find('PATCH', path)).toHaveLength(2))
  expect(api.find('PATCH', path)[0]!.body).toEqual({ version: 2, instruction: 'Neu' })
  expect(api.find('PATCH', path)[1]!.body).toEqual({ version: 3, instruction: 'Neu' })
})

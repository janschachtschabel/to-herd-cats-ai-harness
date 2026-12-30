import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi, page } from '@/test/api'
import { shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

const PATH = '/api/admin/board-settings'

function api(extra: Record<string, unknown> = {}) {
  return mockApi({
    ...shellRoutes(makeMe(['board.manage'])),
    'GET /api/spaces': page([]),
    [`GET ${PATH}`]: { enabled: true, version: 2 },
    ...extra,
  })
}

async function switchOff() {
  const { user } = await renderApp('/admin/whiteboards')
  await user.click(await screen.findByRole('checkbox', { name: 'Whiteboards anbieten' }))
  await user.click(screen.getByRole('button', { name: 'Speichern' }))
  return user
}

const question = () => screen.findByRole('alertdialog', { name: 'Whiteboards ausschalten?' })

describe('the switch of the whiteboards', () => {
  test('switching off asks first', async () => {
    const mocked = api({ [`PUT ${PATH}`]: { enabled: false, version: 3 } })
    const user = await switchOff()
    const dialog = await question()
    expect(mocked.find('PUT', PATH)).toHaveLength(0)
    await user.click(within(dialog).getByRole('button', { name: 'Ausschalten' }))
    await waitFor(() =>
      expect(mocked.find('PUT', PATH)[0]?.body).toEqual({ enabled: false, version: 2 }),
    )
    await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())
    expect(screen.getByRole('checkbox')).not.toBeChecked()
  })

  test('a conflict is said in the form, and her choice stays', async () => {
    api({ [`PUT ${PATH}`]: apiError(409, 'board.settings_version_conflict') })
    const user = await switchOff()
    await user.click(within(await question()).getByRole('button', { name: 'Ausschalten' }))
    expect(await screen.findByText(/hat diesen Eintrag inzwischen geändert/)).toBeInTheDocument()
    expect(screen.getByRole('checkbox')).not.toBeChecked()
  })
})

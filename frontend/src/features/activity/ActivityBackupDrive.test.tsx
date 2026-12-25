import { screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { ADMIN_PERMISSIONS, makeMe, mockApi, page } from '@/test/api'
import { makeActivity, shellRoutes } from '@/test/messaging'
import { renderApp } from '@/test/render'

test('backups no longer copied to Google Drive are told and lead to the backup page', async () => {
  mockApi({
    ...shellRoutes(makeMe([...ADMIN_PERMISSIONS, 'backup.manage']), []),
    'GET /api/activity': page([
      makeActivity({
        reason: 'backup_drive',
        conversation: null,
        message_id: null,
        author: null,
        snippet: '',
      }),
    ]),
  })
  const { user, router } = await renderApp('/activity')
  const text = await screen.findByText(/nicht mehr nach Google Drive kopiert/)
  await user.click(within(text.closest('li')!).getByRole('button', { name: 'Öffnen' }))
  expect(router.state.location.pathname).toBe('/admin/backup')
})

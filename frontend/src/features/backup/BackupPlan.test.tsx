import { screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Permission } from '@/lib/api'
import { ADMIN_PERMISSIONS, apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import { dailyAt } from './plan'

const OWNER: Permission[] = [...ADMIN_PERMISSIONS, 'backup.manage']

function setting(name: string, value: string | number | null, shown = 'value') {
  return { name, value, shown, default: false }
}

const system = (offsite: 'set' | 'unset') => ({
  version: '1.0.0',
  groups: [
    {
      key: 'backup',
      settings: [
        setting('HERD_BACKUP_SCHEDULE', '15 3 * * *'),
        setting('HERD_BACKUP_KEEP_DAILY', 7),
        setting('HERD_BACKUP_KEEP_WEEKLY', 4),
        setting('HERD_BACKUP_KEEP_MONTHLY', 6),
        setting('HERD_BACKUP_OFFSITE_REPOSITORY', null, offsite),
        setting('HERD_BACKUP_UPLOAD_MAX_BYTES', 2 * 1024 ** 3),
      ],
    },
  ],
})

describe('the backup page says what the operator set (Task 7: BK1, BK3)', () => {
  test('schedule, retention, offsite and the upload limit', async () => {
    mockApi({
      'GET /api/auth/me': makeMe(OWNER),
      'GET /api/admin/system': system('unset'),
      'GET /api/admin/demo': apiError(404, 'backup.not_found'),
      'GET /api/.*': page([]),
    })
    await renderApp('/admin/backup')
    const plan = await screen.findByRole('complementary', {
      name: 'Plan der automatischen Sicherung',
    })
    expect(plan).toHaveTextContent('täglich um 03:15 Uhr (UTC)')
    expect(plan).toHaveTextContent('letzten 7 Tage, 4 Wochen und 6 Monate')
    expect(plan).toHaveTextContent('nicht eingerichtet')
    expect(screen.getByLabelText('Archiv (.tar)')).toHaveAccessibleDescription(
      /höchstens 2(,0)? GB/,
    )
  })

  test('a schedule that is no daily term is said as written', () => {
    expect(dailyAt('30 2 * * *')).toBe('02:30')
    expect(dailyAt('0 */6 * * *')).toBeNull()
  })
})

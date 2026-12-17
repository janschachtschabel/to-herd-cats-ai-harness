import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, test } from 'vitest'
import { resetMaintenance } from '@/features/shared/maintenance'
import de from '@/locales/de/common.json'
import en from '@/locales/en/common.json'
import { ADMIN_PERMISSIONS, apiError, makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

// Module review RM-2: the demo's own length check answers 422 `demo.password_invalid`
// with `details.reason` `auth.password_too_short`, a code only `demo/service.py`
// gives and nobody words: the dialog then says only that the rules are not met, and
// names the rule (at least 10 characters) nowhere.
const SERVICE = import.meta.glob<string>('../../../../../backend/app/demo/service.py', {
  query: '?raw',
  import: 'default',
  eager: true,
})

beforeEach(() => resetMaintenance())

describe('RM-2: a password too short for the demo people', () => {
  test('every reason the demo service gives itself has a de and an en text', () => {
    const source = Object.values(SERVICE)[0] ?? ''
    const reasons = [...source.matchAll(/_invalid\("auth\.([a-z_]+)"\)/g)].map((m) => m[1]!)
    expect(reasons).toContain('password_too_short')
    for (const reason of reasons) {
      expect((de.errors.auth as Record<string, string>)[reason], `de ${reason}`).toBeTruthy()
      expect((en.errors.auth as Record<string, string>)[reason], `en ${reason}`).toBeTruthy()
    }
  })

  test('the dialog says the rule that was broken', async () => {
    mockApi({
      'GET /api/auth/me': makeMe([...ADMIN_PERMISSIONS, 'backup.manage']),
      'GET /api/spaces': page([]),
      'GET /api/backups': page([]),
      'GET /api/backups/archives': page([]),
      'GET /api/backups/restore': { attempt: null },
      'GET /api/admin/demo': {
        enabled: true,
        fresh: true,
        backup_possible: true,
        load: null,
        people: [],
      },
      'POST /api/admin/demo': apiError(422, 'demo.password_invalid', 'x', {
        reason: 'auth.password_too_short',
      }),
    })
    const { user } = await renderApp('/admin/backup')
    await user.click(await screen.findByRole('button', { name: 'Demo-Daten laden …' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Passwort der Demo-Personen'), 'kurz')
    await user.click(within(dialog).getByRole('button', { name: 'Demo-Daten laden' }))
    // The ruling states the length in the help too, so the refusal is read from its
    // alert alone.
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(/mindestens 10 Zeichen/i)
    expect(within(dialog).getByLabelText('Passwort der Demo-Personen')).toHaveAccessibleDescription(
      /Mindestens 10 Zeichen/,
    )
  })
})

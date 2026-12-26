import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import de from '@/locales/de/system.json'
import en from '@/locales/en/system.json'
import type { Schemas } from '@/lib/api'
import { makeMe, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'

// The backend's list of shown settings (`system_info/listing.py`), read as text.
const LISTING = import.meta.glob<string>(
  '../../../../../backend/app/modules/system_info/listing.py',
  {
    query: '?raw',
    import: 'default',
    eager: true,
  },
)

function shownNames(): string[] {
  const source = Object.values(LISTING)[0] ?? ''
  const list = source.slice(source.indexOf('_LIST'), source.indexOf('GROUPS:'))
  return [...list.matchAll(/\("(HERD_[A-Z0-9_]+)", (?:V|S|ORIG|P)\)/g)].map((m) => m[1] as string)
}

const info: Schemas['SystemInfoOut'] = {
  version: '1.4.0',
  groups: [
    {
      key: 'security',
      settings: [
        { name: 'HERD_SECRET_KEY', value: null, shown: 'set', default: false, reader: 'api' },
        { name: 'HERD_CLAMAV_ADDRESS', value: null, shown: 'unset', default: true, reader: 'api' },
      ],
    },
    {
      key: 'mail',
      settings: [
        {
          name: 'HERD_MAIL_POLL_MINUTES',
          value: 7,
          shown: 'value',
          default: false,
          reader: 'worker',
        },
        {
          name: 'HERD_MAIL_MAX_BYTES',
          value: 26214400,
          shown: 'value',
          default: true,
          reader: 'api',
        },
      ],
    },
  ],
}

describe('the system page', () => {
  test('every shown name has a de and an en text', () => {
    const names = shownNames()
    expect(names.length).toBeGreaterThan(50)
    const deSettings = de.system.settings as Record<string, { label: string; help: string }>
    const enSettings = en.system.settings as Record<string, { label: string; help: string }>
    for (const name of names) {
      expect(deSettings[name]?.label, name).toBeTruthy()
      expect(deSettings[name]?.help, name).toBeTruthy()
      expect(enSettings[name]?.label, name).toBeTruthy()
      expect(enSettings[name]?.help, name).toBeTruthy()
    }
    expect(Object.keys(deSettings).sort()).toEqual([...names].sort())
  })

  test('shows groups, each setting explained, its variable, and set instead of a secret', async () => {
    mockApi({
      'GET /api/auth/me': makeMe(['audit.read']),
      'GET /api/spaces': page([]),
      'GET /api/admin/system': info,
    })
    await renderApp('/admin/system')
    expect(await screen.findByRole('heading', { name: 'System' })).toBeInTheDocument()
    expect(screen.getByText(/Geändert wird es nur in der Umgebung/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /docs\/de\/KONFIGURATION\.md/ })).toHaveAttribute(
      'href',
      expect.stringContaining('docs/de/KONFIGURATION.md'),
    )
    const security = screen.getByRole('region', { name: 'Sicherheit' })
    const secret = within(security).getByRole('row', { name: /Geheimschlüssel/ })
    expect(within(secret).getByText('HERD_SECRET_KEY')).toBeInTheDocument()
    expect(within(secret).getByText('gesetzt')).toBeInTheDocument()
    expect(within(security).getByRole('row', { name: /Virenprüfung/ })).toHaveTextContent(
      'nicht gesetzt',
    )
    const mail = screen.getByRole('region', { name: 'E-Mail' })
    const poll = within(mail).getByRole('row', { name: /Eingang abholen/ })
    expect(poll).toHaveTextContent('7')
    expect(poll).not.toHaveTextContent('Standard')
    expect(within(mail).getByRole('row', { name: /Größte Mail/ })).toHaveTextContent('25 MiB')
    expect(screen.getByText(/So oft holt die App neue Mails/)).toBeInTheDocument()
  })

  test('a setting another service reads says where it is set; the directory whether it is there', async () => {
    const elsewhere = (name: string, reader: string) => ({
      name,
      value: null,
      shown: 'elsewhere' as const,
      default: false,
      reader,
    })
    mockApi({
      'GET /api/auth/me': makeMe(['audit.read']),
      'GET /api/spaces': page([]),
      'GET /api/admin/system': {
        version: '1.4.0',
        groups: [
          {
            key: 'backup',
            settings: [
              {
                name: 'HERD_BACKUP_DIR',
                value: null,
                shown: 'absent',
                default: true,
                reader: 'api',
              },
              elsewhere('HERD_BACKUP_OFFSITE_REPOSITORY', 'backup'),
              elsewhere('HERD_BACKUP_ALERT_AFTER_HOURS', 'worker'),
            ],
          },
        ],
      },
    })
    await renderApp('/admin/system')
    const backup = await screen.findByRole('region', { name: 'Sicherung' })
    const dir = within(backup).getByRole('row', { name: /Sicherungsverzeichnis/ })
    expect(dir).toHaveTextContent('nicht vorhanden')
    expect(dir).toHaveTextContent('(Standard)')
    expect(dir).not.toHaveTextContent('gesetzt')
    const offsite = within(backup).getByText('HERD_BACKUP_OFFSITE_REPOSITORY').closest('tr')!
    expect(offsite).toHaveTextContent('wird im Sicherungsdienst eingestellt')
    expect(offsite).not.toHaveTextContent('Standard')
    const alert = within(backup).getByText('HERD_BACKUP_ALERT_AFTER_HOURS').closest('tr')!
    expect(alert).toHaveTextContent('wird im Hintergrunddienst eingestellt')
  })

  test('a member finds no system page', async () => {
    const api = mockApi({
      'GET /api/auth/me': makeMe(['space.create']),
      'GET /api/spaces': page([]),
    })
    await renderApp('/admin/system')
    expect(await screen.findByRole('heading', { name: 'Seite nicht gefunden' })).toBeInTheDocument()
    expect(api.find('GET', '/api/admin/system')).toEqual([])
  })
})

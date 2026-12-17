import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { AUDIT_ACTIONS, AUDIT_AREAS, actionsByArea } from './actions'
import { summarizeDetails } from './describe'

describe('audit details', () => {
  test('changes read as from → to; member ids are left out', () => {
    expect(
      summarizeDetails({
        changes: { name: { from: 'A', to: 'B' }, icon: { from: null, to: '📁' } },
      }),
    ).toBe('name: A → B, icon: – → 📁')
    expect(summarizeDetails({ member_type: 'group', member_id: 'x', role: 'editor' })).toBe(
      'member_type: group, role: editor',
    )
    expect(summarizeDetails(null)).toBe('')
  })

  test('switches, changes inside values and lists read as words (Task 7: A3)', () => {
    const words = {
      key: (key: string) => key,
      value: (_key: string, value: string) => value,
      flag: (on: boolean) => (on ? 'an' : 'aus'),
    }
    expect(summarizeDetails({ enabled: { from: false, to: true } }, words)).toBe(
      'enabled: aus → an',
    )
    expect(summarizeDetails({ fields: ['name', 'icon'], no_ai: true }, words)).toBe(
      'fields: name, icon, no_ai: an',
    )
  })
})

describe('audit actions (Task 7: A1, A2)', () => {
  test.each(['de', 'en'])('every action has a name in %s', (locale) => {
    const t = i18n.getFixedT(locale)
    const unnamed = AUDIT_ACTIONS.filter(
      (action) => !i18n.exists(`audit.actions.${action}`, { lng: locale }),
    )
    expect(unnamed).toEqual([])
    for (const area of AUDIT_AREAS)
      expect(t(`audit.areas.${area.key}`)).not.toBe(`audit.areas.${area.key}`)
  })

  test('every action falls into exactly one area', () => {
    const grouped = actionsByArea().flatMap((area) => area.actions)
    expect([...grouped].sort()).toEqual([...AUDIT_ACTIONS].sort())
  })
})

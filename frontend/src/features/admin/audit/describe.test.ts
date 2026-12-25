import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { AUDIT_ACTIONS, AUDIT_AREAS, actionsByArea } from './actions'
import { detailIds, summarizeDetails } from './describe'
import { AUDIT_DETAILS, AUDIT_TARGETS } from './names'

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

  test('ids are no words: they stand apart, a list of them as a count', () => {
    const id = '0197a3c1-7f00-7000-8000-000000000001'
    const details = { space_id: id, skill_ids: [id, id], agent: id, name: 'Hilda', path: ['a'] }
    expect(summarizeDetails(details)).toBe('skill_ids: 2, name: Hilda, path: a')
    expect(detailIds(details)).toBe(`space_id: ${id}\nskill_ids: ${id}, ${id}\nagent: ${id}`)
    expect(detailIds({ name: 'Hilda' })).toBeUndefined()
  })

  test('the changed fields are named like the details themselves', () => {
    const words = {
      key: (key: string) => ({ description_md: 'Beschreibung' })[key] ?? key,
      value: (_key: string, value: string) => value,
    }
    expect(summarizeDetails({ fields: ['description_md'] }, words)).toBe('fields: Beschreibung')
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

  // What the backend records (`target_type` and details in `app/modules`).
  test.each(['de', 'en'])('every kind of target and detail has a name in %s', (locale) => {
    const unnamed = [
      ...AUDIT_TARGETS.map((target) => `audit.targets.${target}`),
      ...AUDIT_DETAILS.map((detail) => `audit.detailKeys.${detail}`),
    ].filter((key) => !i18n.exists(key, { lng: locale, fallbackLng: [] }))
    expect(unnamed).toEqual([])
  })

  test('every action falls into exactly one area', () => {
    const grouped = actionsByArea().flatMap((area) => area.actions)
    expect([...grouped].sort()).toEqual([...AUDIT_ACTIONS].sort())
  })
})

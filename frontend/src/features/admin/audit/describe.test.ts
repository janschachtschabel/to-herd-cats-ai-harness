import { describe, expect, test } from 'vitest'
import i18n from '@/lib/i18n'
import { AUDIT_ACTIONS, AUDIT_AREAS, actionsByArea } from './actions'
import { detailIds, summarizeDetails } from './describe'
import { AUDIT_DETAILS, AUDIT_TARGETS } from './names'
import { AUDIT_VALUES } from './values'
import { detailWords } from './words'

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
    expect(detailIds(details)).toEqual([
      `space_id: ${id}`,
      `skill_ids: ${id}, ${id}`,
      `agent: ${id}`,
    ])
    expect(detailIds({ name: 'Hilda' })).toEqual([])
  })

  test('a change from one id to another says that it changed; its ids are kept', () => {
    const id = '0197a3c1-7f00-7000-8000-000000000001'
    const details = {
      changes: { connection_id: { from: null, to: id }, level: { from: 1, to: 2 } },
    }
    const words = { key: (key: string) => key, value: (_: string, v: string) => v }
    expect(summarizeDetails(details, { ...words, changed: 'geändert' })).toBe(
      'connection_id: geändert, level: 1 → 2',
    )
    expect(detailIds(details)).toEqual([`connection_id: – → ${id}`])
  })

  test('changes named without their values are listed (a sign-in provider)', () => {
    expect(summarizeDetails({ changes: ['enabled', 'scopes'] })).toBe('changes: enabled, scopes')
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

  test.each(['de', 'en'])('every fixed value of a detail has a word in %s', (locale) => {
    const unworded = Object.entries(AUDIT_VALUES)
      .flatMap(([detail, values]) => values.map((value) => `audit.words.${detail}.${value}`))
      .filter((key) => !i18n.exists(key, { lng: locale, fallbackLng: [] }))
    expect(unworded).toEqual([])
  })

  test('every action falls into exactly one area', () => {
    const grouped = actionsByArea().flatMap((area) => area.actions)
    expect([...grouped].sort()).toEqual([...AUDIT_ACTIONS].sort())
  })
})

describe('details as people read them', () => {
  const said = (details: Record<string, unknown>) =>
    summarizeDetails(details, detailWords(i18n.getFixedT('de')))

  test('an object reads as names and values, never as JSON', () => {
    const chat = said({ areas: { mail: 'ask', wiki: 'read' }, enabled: true })
    expect(chat).toBe(
      'Was der Chat darf (E-Mail: mit Rückfrage, Wissen und Dateien: nur lesen), Eingeschaltet: an',
    )
    expect(said({ tools: { read_page: 'allow' } })).toBe('Werkzeuge (Seite lesen: erlaubt)')
    expect(
      said({ changes: { prices: { from: {}, to: { 'gpt-6': { input: '1', output: '2' } } } } }),
    ).toBe('Preise: – → gpt-6: (Eingabe: 1, Ausgabe: 2)')
    const id = '0197a3c1-7f00-7000-8000-000000000001'
    expect(said({ groups: [{ group_id: id, connection_id: id, model: 'm' }] })).toBe(
      'Gruppen: Modell: m',
    )
  })

  test('fixed words are translated, everything else stays as written', () => {
    expect(said({ agents: 'made', status: 'active', kind: 'internal' })).toBe(
      'Agenten: angelegt, Status: Aktiv, Art: In der App',
    )
    expect(said({ name: 'active', model: 'gpt-6', reason: 'Ich prüfe eine Beschwerde' })).toBe(
      'Name: active, Modell: gpt-6, Grund: Ich prüfe eine Beschwerde',
    )
  })

  test('a code is said in its own words', () => {
    expect(said({ code: 'archive.truncated' })).toBe(
      'Grund: Das Archiv ist unvollständig (abgeschnitten).',
    )
  })
})

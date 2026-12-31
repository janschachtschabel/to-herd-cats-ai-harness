import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import type { Schemas } from '@/lib/api'
import { apiError, makeMe, makeSpace, mockApi, page } from '@/test/api'
import { renderApp } from '@/test/render'
import { makeSkillDetail } from '@/test/skills'
import { byCategory } from './state'

type Entry = Schemas['LibraryEntryOut']
type Detail = Schemas['LibraryEntryDetailOut']

const admin = makeMe(['skill.manage', 'ai.use', 'directory.read'])
const space = makeSpace({ name: 'Handbuch', my_role: 'moderator' })

function entry(overrides: Partial<Entry> = {}): Entry {
  return {
    name: 'competitive-brief',
    category: 'product',
    title: { de: 'Wettbewerbsanalyse', en: 'Competitive brief' },
    summary: { de: 'Vergleicht Wettbewerber.', en: 'Compares competitors.' },
    description: 'Compare competitors.',
    state: 'available',
    skill_id: null,
    skill_version: null,
    skill_language: null,
    ...overrides,
  }
}

function detail(overrides: Partial<Detail> = {}): Detail {
  return {
    ...entry(),
    language: 'de',
    content: '# Competitive brief\n\nCompare the field.\n',
    source: {
      repository: 'https://github.com/anthropics/knowledge-work-plugins',
      commit: 'f25a35d97b8f776bae5361a19172c4d23b7694d6',
      path: 'product-management/skills/competitive-brief/SKILL.md',
      license: 'Apache-2.0',
    },
    ...overrides,
  }
}

const spec = entry({
  name: 'write-spec',
  title: { de: 'Spezifikation schreiben', en: 'Write a specification' },
})
const ticket = entry({
  name: 'ticket-triage',
  category: 'support',
  title: { de: 'Anfragen sortieren', en: 'Triage tickets' },
  state: 'adopted',
  skill_id: 's1',
  skill_version: 1,
  skill_language: 'en',
})

function spaceRoutes(extra: Record<string, unknown> = {}) {
  return {
    'GET /api/spaces': page([space]),
    'GET /api/spaces/:id': space,
    'GET /api/spaces/:id/pages/tree': page([]),
    'GET /api/spaces/:id/proposals': page([]),
    'GET /api/skills': page([]),
    'GET /api/skill-proposals': page([]),
    ...extra,
  }
}

describe('skill library', () => {
  test('groups by category in order and sorts by title', () => {
    const groups = byCategory([ticket, spec, entry()], 'de')
    expect(groups.map((g) => g.category)).toEqual(['product', 'support'])
    expect(groups[0]!.entries.map((e) => e.name)).toEqual(['write-spec', 'competitive-brief'])
  })

  test('a category without a skill is never shown (review RW1-11)', () => {
    // The shipped library holds no skill of sales or productivity: neither heads a group.
    const groups = byCategory([ticket, spec, entry()], 'de')
    expect(groups.every((g) => g.entries.length > 0)).toBe(true)
    expect(groups.map((g) => g.category)).not.toContain('sales')
    expect(groups.map((g) => g.category)).not.toContain('productivity')
    expect(byCategory([], 'de')).toEqual([])
  })

  test('a moderator adopts skills into her space and reads what was skipped', async () => {
    const api = mockApi({
      'GET /api/auth/me': makeMe(['ai.use']),
      ...spaceRoutes({
        'GET /api/skill-library': page([entry(), spec, ticket]),
        'POST /api/skill-library/adopt': {
          adopted: [{ name: 'write-spec', skill_id: 'n1' }],
          skipped: [{ name: 'competitive-brief', reason: 'exists' }],
        },
      }),
    })
    const { user } = await renderApp(`/spaces/${space.id}/skills`)
    await user.click(await screen.findByRole('button', { name: 'Aus Bibliothek …' }))
    const dialog = await screen.findByRole('dialog')
    expect(await within(dialog).findByRole('heading', { name: 'Produkt' })).toBeInTheDocument()
    expect(within(dialog).getByRole('heading', { name: 'Kundenservice' })).toBeInTheDocument()
    expect(within(dialog).getAllByRole('heading', { level: 3 })).toHaveLength(2)
    expect(within(dialog).queryByRole('heading', { name: 'Vertrieb' })).not.toBeInTheDocument()
    expect(within(dialog).getByText('auf Englisch übernommen')).toBeInTheDocument()
    expect(within(dialog).getByLabelText('Anfragen sortieren')).toBeDisabled()
    expect(api.find('GET', '/api/skill-library')[0]?.query.get('space_id')).toBe(space.id)

    await user.click(within(dialog).getByLabelText('Wettbewerbsanalyse'))
    await user.click(within(dialog).getByLabelText('Spezifikation schreiben'))
    await user.click(within(dialog).getByRole('button', { name: '2 Skills übernehmen' }))
    const status = await within(dialog).findByRole('status')
    expect(status).toHaveTextContent('1 Skill übernommen.')
    expect(status).toHaveTextContent('competitive-brief')
    expect(status).toHaveTextContent('Einen Skill dieses Namens gibt es hier schon')
    expect(api.find('POST', '/api/skill-library/adopt')[0]?.body).toEqual({
      names: ['competitive-brief', 'write-spec'],
      space_id: space.id,
      language: 'de',
    })
  })

  test('a viewer is offered no library', async () => {
    mockApi({
      'GET /api/auth/me': makeMe(['ai.use']),
      ...spaceRoutes({ 'GET /api/spaces/:id': { ...space, my_role: 'viewer' } }),
    })
    await renderApp(`/spaces/${space.id}/skills`)
    await screen.findByRole('heading', { name: 'Skills dieses Bereichs' })
    expect(screen.queryByRole('button', { name: 'Aus Bibliothek …' })).not.toBeInTheDocument()
  })

  test('the preview shows the text, source and licence, and refreshes after asking', async () => {
    let shown = detail({ state: 'differs', skill_id: 's1', skill_version: 1 })
    let refreshes = 0
    const api = mockApi({
      'GET /api/auth/me': admin,
      'GET /api/spaces': page([space]),
      'GET /api/skills': page([]),
      'GET /api/skill-proposals': page([]),
      'GET /api/skill-library': page([entry({ state: 'differs', skill_id: 's1' })]),
      'GET /api/skill-library/:name': () => shown,
      'POST /api/skill-library/:name/refresh': () => {
        refreshes += 1
        if (refreshes === 1) {
          shown = detail({ state: 'differs', skill_id: 's1', skill_version: 2 })
          return apiError(409, 'skill.version_conflict')
        }
        shown = detail({ state: 'adopted', skill_id: 's1', skill_version: 3, skill_language: 'de' })
        return makeSkillDetail({ id: 's1', version: 3 })
      },
    })
    const { user } = await renderApp('/admin/skills')
    await user.click(screen.getByRole('button', { name: 'Aus Bibliothek …' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(
      await within(dialog).findByRole('button', { name: 'Wettbewerbsanalyse ansehen' }),
    )
    expect(
      await within(dialog).findByRole('heading', { name: 'Competitive brief' }),
    ).toBeInTheDocument()
    expect(within(dialog).getByText(/Lizenz Apache-2.0/)).toBeInTheDocument()
    expect(within(dialog).getByRole('link', { name: 'Quelle' })).toHaveAttribute(
      'href',
      'https://github.com/anthropics/knowledge-work-plugins',
    )
    const ask = () =>
      user.click(within(dialog).getByRole('button', { name: 'Auf Bibliotheksstand bringen …' }))
    const confirm = () =>
      user.click(within(dialog).getByRole('button', { name: 'Ja, auf Bibliotheksstand bringen' }))
    await ask()
    await confirm()
    await user.click(await within(dialog).findByRole('button', { name: 'Aktuelle Fassung laden' }))
    const path = '/api/skill-library/competitive-brief/refresh'
    await waitFor(() =>
      expect(api.find('GET', '/api/skill-library/competitive-brief').length).toBeGreaterThan(1),
    )
    await ask()
    await confirm()
    expect(await within(dialog).findByRole('status')).toHaveTextContent(
      'Der Skill steht jetzt auf dem Stand der Bibliothek.',
    )
    expect(api.find('POST', path).map((c) => c.body)).toEqual([
      { skill_id: 's1', version: 1, language: 'de' },
      { skill_id: 's1', version: 2, language: 'de' },
    ])
  })

  test('the instructions come in the chosen language, and an adopted skill can change', async () => {
    let held: 'de' | 'en' = 'en'
    const api = mockApi({
      'GET /api/auth/me': admin,
      'GET /api/spaces': page([space]),
      'GET /api/skills': page([]),
      'GET /api/skill-proposals': page([]),
      'GET /api/skill-library': () =>
        page([entry({ state: 'adopted', skill_id: 's1', skill_version: 1, skill_language: held })]),
      'GET /api/skill-library/:name': (call: { query: URLSearchParams }) => {
        const language = call.query.get('language') === 'en' ? 'en' : 'de'
        return detail({
          state: 'adopted',
          skill_id: 's1',
          skill_version: held === 'en' ? 1 : 2,
          skill_language: held,
          language,
          content: language === 'de' ? 'Vergleiche das Feld.' : 'Compare the field.',
        })
      },
      'POST /api/skill-library/:name/refresh': () => {
        held = 'de'
        return makeSkillDetail({ id: 's1', version: 2 })
      },
    })
    const { user } = await renderApp('/admin/skills')
    await user.click(screen.getByRole('button', { name: 'Aus Bibliothek …' }))
    const dialog = await screen.findByRole('dialog')
    const choice = within(dialog).getByLabelText('Sprache der Anweisungen')
    expect(choice).toHaveValue('de')
    await user.click(
      await within(dialog).findByRole('button', { name: 'Wettbewerbsanalyse ansehen' }),
    )
    expect(await within(dialog).findByText('Vergleiche das Feld.')).toBeInTheDocument()
    await user.selectOptions(within(dialog).getByLabelText('Sprache der Anweisungen'), 'en')
    expect(await within(dialog).findByText('Compare the field.')).toBeInTheDocument()
    // It holds the English text already: nothing to change to.
    expect(within(dialog).queryByRole('button', { name: /umstellen/ })).not.toBeInTheDocument()

    await user.selectOptions(within(dialog).getByLabelText('Sprache der Anweisungen'), 'de')
    await user.click(await within(dialog).findByRole('button', { name: 'Auf Deutsch umstellen …' }))
    await user.click(within(dialog).getByRole('button', { name: 'Ja, auf Deutsch umstellen' }))
    expect(await within(dialog).findByRole('status')).toHaveTextContent('Stand der Bibliothek')
    expect(api.find('POST', '/api/skill-library/competitive-brief/refresh')[0]?.body).toEqual({
      skill_id: 's1',
      version: 1,
      language: 'de',
    })
  })

  test('a failing list says so and offers to try again', async () => {
    mockApi({
      'GET /api/auth/me': admin,
      'GET /api/spaces': page([space]),
      'GET /api/skills': page([]),
      'GET /api/skill-proposals': page([]),
      'GET /api/skill-library': apiError(500, 'internal'),
    })
    const { user } = await renderApp('/admin/skills')
    await user.click(screen.getByRole('button', { name: 'Aus Bibliothek …' }))
    const dialog = await screen.findByRole('dialog')
    expect(await within(dialog).findByRole('button', { name: 'Erneut versuchen' })).toBeVisible()
    expect(within(dialog).getByRole('button', { name: '0 Skills übernehmen' })).toBeDisabled()
  })
})

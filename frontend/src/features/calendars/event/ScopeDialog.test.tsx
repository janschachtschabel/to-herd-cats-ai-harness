import { screen, waitFor } from '@testing-library/react'
import { describe, expect, test, vi } from 'vitest'
import { mockApi } from '@/test/api'
import { makeEvent } from '@/test/calendars'
import { renderWithQuery } from '@/test/withQuery'
import type { Choice, Target } from './change'
import { ScopeDialog } from './ScopeDialog'

const series = makeEvent({ id: 'series', rrule: 'FREQ=WEEKLY;BYDAY=TH', version: 4 })
const all: Target = { eventId: 'series', version: 4, scope: 'all', base: series }

function scope(props: Partial<Parameters<typeof ScopeDialog>[0]> = {}) {
  const onConfirm = vi.fn<(choice: Choice) => void>()
  const view = renderWithQuery(
    <ScopeDialog
      open
      onOpenChange={() => {}}
      action="save"
      choices={['this', 'following', 'all']}
      pending={false}
      error={null}
      onConfirm={onConfirm}
      {...props}
    />,
  )
  return { ...view, onConfirm }
}

describe('scope dialog', () => {
  test('„alle“ with a new rule shows what the dry run drops before saving', async () => {
    const api = mockApi({
      'PATCH /api/events/:id': {
        event: series,
        dropped_overrides: 2,
        dropped_exdates: 1,
      },
    })
    const body = { version: 4, rrule: 'FREQ=DAILY' }
    const view = scope({
      blocked: { this: 'Eine neue Regel gilt nicht für einen einzelnen Termin.' },
      preview: (choice) => (choice === 'all' ? { target: all, body } : null),
    })
    const only = screen.getByRole('radio', { name: /Nur dieser Termin/ })
    expect(only).toBeDisabled()
    expect(screen.getByText('Eine neue Regel gilt nicht für einen einzelnen Termin.')).toBeVisible()
    // The first choice open to it is taken: no dry run for „dieser und folgende“.
    expect(screen.getByRole('radio', { name: /Dieser und alle folgenden/ })).toBeChecked()
    expect(api.calls).toHaveLength(0)

    await view.user.click(screen.getByRole('radio', { name: /Alle Termine der Serie/ }))
    expect(
      await screen.findByText(
        'Dabei entfallen 2 einzeln geänderte Termine und 1 gelöschtes Vorkommen.',
      ),
    ).toBeInTheDocument()
    const [dry] = api.find('PATCH', '/api/events/series')
    expect(dry!.query.get('dry_run')).toBe('true')
    expect(dry!.query.get('scope')).toBe('all')
    expect(dry!.body).toEqual(body)
    expect(view.onConfirm).not.toHaveBeenCalled()

    await view.user.click(screen.getByRole('button', { name: 'Speichern' }))
    expect(view.onConfirm).toHaveBeenCalledWith('all')
  })

  test('a dry run that drops nothing says so', async () => {
    mockApi({
      'PATCH /api/events/:id': { event: series, dropped_overrides: 0, dropped_exdates: 0 },
    })
    scope({ preview: () => ({ target: all, body: { version: 4, rrule: 'FREQ=DAILY' } }) })
    expect(await screen.findByText('Dabei entfällt nichts.')).toBeInTheDocument()
  })

  test('deleting asks which occurrences go and confirms the choice', async () => {
    mockApi({})
    const view = scope({ action: 'delete' })
    expect(screen.getByRole('heading', { name: 'Serientermin löschen' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /Nur dieser Termin/ })).toBeChecked()
    await view.user.click(screen.getByRole('radio', { name: /Dieser und alle folgenden/ }))
    await view.user.click(screen.getByRole('button', { name: 'Löschen' }))
    await waitFor(() => expect(view.onConfirm).toHaveBeenCalledWith('following'))
  })

  test('a single event is deleted after a plain confirmation', async () => {
    mockApi({})
    const view = scope({ action: 'delete', choices: ['all'] })
    expect(screen.getByRole('heading', { name: 'Termin löschen' })).toBeInTheDocument()
    expect(screen.queryByRole('radio')).toBeNull()
    await view.user.click(screen.getByRole('button', { name: 'Löschen' }))
    expect(view.onConfirm).toHaveBeenCalledWith('all')
  })
})

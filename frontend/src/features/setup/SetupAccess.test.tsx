import { screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeMe, mockApi } from '@/test/api'
import { renderApp } from '@/test/render'

const CODE = 'ABCDE-FGHIJ-KLMNO-PQRST'

function open() {
  const owner = makeMe(['backup.manage'])
  return mockApi({
    'GET /api/auth/me': apiError(401, 'auth.required'),
    'GET /api/setup/status': { open: true },
    'POST /api/setup/code': { status: 204 },
    'POST /api/setup': { status: 201, body: owner },
  })
}

/** Every control's description: its `aria-describedby` targets, joined. */
function described(control: Element): string {
  return (control.getAttribute('aria-describedby') ?? '')
    .split(' ')
    .filter(Boolean)
    .map((id) => document.getElementById(id)?.textContent ?? '')
    .join(' ')
    .trim()
}

function controls(): Element[] {
  return [...document.querySelectorAll('main input, main select, main textarea')]
}

describe('the setup wizard for every one', () => {
  test('every field has its help text', async () => {
    open()
    const { user } = await renderApp('/setup')
    await screen.findByLabelText('Einrichtungscode')
    const first = controls()
    expect(first.length).toBe(3)
    for (const control of first) expect(described(control)).not.toBe('')
    await user.type(screen.getByLabelText('Einrichtungscode'), CODE)
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    await screen.findByLabelText('Name der Organisation')
    const second = controls()
    expect(second.length).toBe(5)
    for (const control of second) expect(described(control)).not.toBe('')
  })

  test('each step moves the focus to its heading', async () => {
    open()
    const { user } = await renderApp('/setup')
    expect(await screen.findByRole('heading', { name: 'Sprache und Code' })).toHaveFocus()
    await user.type(screen.getByLabelText('Einrichtungscode'), CODE)
    await user.keyboard('{Enter}')
    expect(await screen.findByRole('heading', { name: 'Organisation und Konto' })).toHaveFocus()
    await user.click(screen.getByRole('button', { name: 'Zurück' }))
    expect(await screen.findByRole('heading', { name: 'Sprache und Code' })).toHaveFocus()
    expect(screen.getByLabelText('Einrichtungscode')).toHaveValue(CODE)
  })

  test('the step in view is marked in the list of steps', async () => {
    open()
    await renderApp('/setup')
    const steps = await screen.findByRole('list', { name: 'Schritte' })
    expect(steps.querySelector('[aria-current="step"]')).toHaveTextContent('Sprache und Code')
  })

  test('the code is kept nowhere but in the page', async () => {
    open()
    const { user } = await renderApp('/setup')
    const field = await screen.findByLabelText('Einrichtungscode')
    expect(field).toHaveAttribute('autocomplete', 'off')
    await user.type(field, CODE)
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    await user.type(await screen.findByLabelText('Name der Organisation'), 'Hafenwerk eG')
    await user.type(screen.getByLabelText('Dein Name'), 'Olga Ober')
    await user.type(screen.getByLabelText('E-Mail-Adresse'), 'olga@hafenwerk.example')
    await user.type(screen.getByLabelText('Passwort'), 'Hafenkran-Morgenrot-17')
    await user.click(screen.getByRole('button', { name: 'Weiter' }))
    await user.click(await screen.findByRole('button', { name: 'Einrichten' }))
    const stored = [localStorage, sessionStorage].flatMap((store) =>
      Object.keys(store).map((key) => store.getItem(key) ?? ''),
    )
    expect(stored.join(' ')).not.toContain(CODE)
    expect(stored.join(' ')).not.toContain('Hafenkran')
  })

  test('the hint says where the code stands', async () => {
    open()
    await renderApp('/setup')
    const field = await screen.findByLabelText('Einrichtungscode')
    expect(described(field)).toMatch(/Containers app/)
    expect(described(field)).toMatch(/docker compose logs app/)
    expect(screen.getByRole('link', { name: /Server mit Docker/ })).toHaveAttribute(
      'href',
      expect.stringContaining('docs/de/DOCKER-SERVER.md'),
    )
  })
})

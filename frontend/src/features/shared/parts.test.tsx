import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useRef, useState } from 'react'
import { expect, test } from 'vitest'
import { Breadcrumbs } from './Breadcrumbs'
import { FilteredEmpty } from './FilteredEmpty'
import { PageSections } from './PageSections'

test('the way up is links, the page itself is the current one', () => {
  render(
    <Breadcrumbs label="Pfad" current="Urlaub">
      <a href="/a">Handbuch</a>
      {false}
      <a href="/b">Start</a>
    </Breadcrumbs>,
  )
  const items = within(screen.getByRole('navigation', { name: 'Pfad' })).getAllByRole('listitem')
  expect(items.map((item) => item.textContent)).toEqual(['Handbuch', 'Start', 'Urlaub'])
  expect(items[2]).toHaveAttribute('aria-current', 'page')
})

function Long({ late }: { late: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  return (
    <>
      <PageSections within={ref} level="h3" />
      <div ref={ref}>
        <h3 id="a">Mitglieder</h3>
        <h3 id="b">Tags</h3>
        <h3>Ohne Sprungziel</h3>
        {late && <h3 id="c">Status</h3>}
      </div>
    </>
  )
}

test('a long page lists the sections that are there, also one that comes later', async () => {
  const { rerender } = render(<Long late={false} />)
  expect(screen.queryByRole('navigation')).toBeNull()
  rerender(<Long late />)
  const nav = await screen.findByRole('navigation', { name: 'Auf dieser Seite' })
  await waitFor(() =>
    expect(
      within(nav)
        .getAllByRole('link')
        .map((a) => a.getAttribute('href')),
    ).toEqual(['#a', '#b', '#c']),
  )
})

function Filtered() {
  const [q, setQ] = useState('x')
  return (
    <main>
      <h1>Dateien</h1>
      {q ? <FilteredEmpty text="Nichts passt." onReset={() => setQ('')} /> : <p>Alles</p>}
    </main>
  )
}

test('an empty result leads back to everything and keeps the focus on the page', async () => {
  render(<Filtered />)
  await userEvent.click(screen.getByRole('button', { name: 'Filter zurücksetzen' }))
  expect(screen.getByText('Alles')).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Dateien' })).toHaveFocus()
})

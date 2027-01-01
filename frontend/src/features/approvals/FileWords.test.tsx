import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { makeMe, makeSpace, mockApi } from '@/test/api'
import { makeApproval } from '@/test/runs'
import { renderWithRouter } from '@/test/withRouter'
import { ApprovalWords } from './ApprovalWords'

const SPACE = '00000000-0000-7000-8000-0000000000bb'

async function show(tool: string, args: Record<string, unknown>) {
  mockApi({
    'GET /api/auth/me': makeMe(['ai.use']),
    'GET /api/spaces/:id': makeSpace({ id: SPACE, name: 'Vertrieb' }),
  })
  const approval = makeApproval({ tool, summary: `${tool}: space_id=${SPACE}`, args })
  await renderWithRouter(<ApprovalWords approval={approval} />)
}

test('a spreadsheet: its name, its sheets, and the space the server found for it', async () => {
  const rows = [
    ['Stuhl', 40],
    ['Tisch', 120],
  ]
  const columns = [{ title: 'Was' }, { title: 'Preis' }]
  await show('create_spreadsheet', {
    title: 'Kosten',
    file_name: 'Kosten 2027',
    sheets: [{ name: 'Büro', columns, rows }],
  })
  expect(await screen.findByText('Titel: Kosten')).toBeInTheDocument()
  expect(screen.getByText('Dateiname: Kosten 2027')).toBeInTheDocument()
  expect(screen.getByText('Blatt „Büro“: Was, Preis (2 Zeilen)')).toBeInTheDocument()
  expect(await screen.findByText('Bereich: Vertrieb')).toBeInTheDocument()
})

test('a document: its title alone, and arguments that are not as they should be', async () => {
  await show('create_document', { title: 'Brief', content_md: 'x', sheets: 'keine' })
  expect(await screen.findByText('Titel: Brief')).toBeInTheDocument()
  expect(screen.queryByText(/Blatt|Dateiname/)).toBeNull()
})

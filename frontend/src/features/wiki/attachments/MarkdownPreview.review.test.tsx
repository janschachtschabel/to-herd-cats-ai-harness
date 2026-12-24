// RA6-4 and RA6-9 (review M5 rest Task 6): a closed preview keeps no text, and the
// preview neither names an outside image oddly nor gives its headings the page's ids.
import { screen, waitFor, within } from '@testing-library/react'
import { useState } from 'react'
import { describe, expect, test } from 'vitest'
import { makeAttachment, mockApi } from '@/test/api'
import { renderWithRouter } from '@/test/withRouter'
import { MarkdownPreviewDialog } from './MarkdownPreviewDialog'

const DONE = {
  state: 'done',
  error_code: null,
  truncated: false,
  converted_at: '2026-12-18T10:00:00Z',
  switched_off: false,
  version: 2,
} as const

const file = makeAttachment({ id: 'file-1', filename: 'notizen.md', conversion: DONE })

function Opener() {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>
        öffnen
      </button>
      <MarkdownPreviewDialog
        attachment={file}
        spaceId="space-1"
        open={open}
        onOpenChange={setOpen}
      />
    </>
  )
}

describe('the preview, after review', () => {
  test('reopened, it never shows the text it showed before', async () => {
    let text = 'Alter Absatz'
    let release = () => {}
    let held = Promise.resolve()
    mockApi({
      'GET /api/attachments/:id/markdown': async () => {
        await held
        return { ...DONE, markdown: text }
      },
    })
    const { user } = await renderWithRouter(<Opener />)
    await user.click(screen.getByRole('button', { name: 'öffnen' }))
    await screen.findByText('Alter Absatz')
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    text = 'Neuer Absatz'
    held = new Promise<void>((resolve) => (release = resolve))
    await user.click(screen.getByRole('button', { name: 'öffnen' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).queryByText('Alter Absatz')).toBeNull()
    release()
    expect(await within(dialog).findByText('Neuer Absatz')).toBeInTheDocument()
  })

  test('an outside image without words reads neutrally', async () => {
    mockApi({
      'GET /api/attachments/:id/markdown': {
        ...DONE,
        markdown: 'Vorher ![](https://tracker.example/p.png) nachher',
      },
    })
    await renderWithRouter(
      <MarkdownPreviewDialog attachment={file} spaceId="space-1" open onOpenChange={() => {}} />,
    )
    const dialog = await screen.findByRole('dialog')
    expect(await within(dialog).findByText('[Bild von außen]')).toBeInTheDocument()
    expect(dialog.querySelector('img')).toBeNull()
  })

  test('headings in the preview carry no ids, so no anchor moves the page behind', async () => {
    mockApi({
      'GET /api/attachments/:id/markdown': { ...DONE, markdown: '# Abschnitt\n\n## Weiter' },
    })
    await renderWithRouter(
      <MarkdownPreviewDialog attachment={file} spaceId="space-1" open onOpenChange={() => {}} />,
    )
    const dialog = await screen.findByRole('dialog')
    const first = await within(dialog).findByRole('heading', { name: 'Abschnitt' })
    expect(first).not.toHaveAttribute('id')
    expect(within(dialog).getByRole('heading', { name: 'Weiter' })).not.toHaveAttribute('id')
  })
})

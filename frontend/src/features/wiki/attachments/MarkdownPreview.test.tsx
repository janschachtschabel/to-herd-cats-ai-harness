import { screen, within } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { apiError, makeAttachment, mockApi } from '@/test/api'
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

function answer(markdown: string, extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/attachments/:id/markdown': { ...DONE, markdown, ...extra },
  })
}

async function show(open = true) {
  return renderWithRouter(
    <MarkdownPreviewDialog
      attachment={file}
      spaceId="space-1"
      open={open}
      onOpenChange={() => {}}
    />,
  )
}

describe('the preview of a converted file (Review Focus 5)', () => {
  test('nothing is asked before the preview opens', async () => {
    const mocked = answer('# Titel')
    await show(false)
    expect(mocked.calls.filter((c) => c.path.endsWith('/markdown'))).toEqual([])
  })

  test('the text renders as a page does, under the file’s name', async () => {
    answer('# Titel\n\nEin **wichtiger** Satz.')
    await show()
    const dialog = await screen.findByRole('dialog', { name: 'Vorschau: notizen.md' })
    expect(await within(dialog).findByRole('heading', { name: 'Titel' })).toBeInTheDocument()
    expect(within(dialog).getByText('wichtiger', { selector: 'strong' })).toBeInTheDocument()
  })

  test('raw HTML stays text and never becomes elements', async () => {
    answer('Vorher <script>alert(1)</script> <img src=x onerror=alert(2)> <b>fett</b> nachher')
    await show()
    const dialog = await screen.findByRole('dialog')
    await within(dialog).findByText(/Vorher/)
    expect(dialog.querySelector('script, b, img')).toBeNull()
  })

  test('a javascript: link is no link', async () => {
    answer('[klick](javascript:alert(1)) und [gut](https://example.org/)')
    await show()
    const dialog = await screen.findByRole('dialog')
    await within(dialog).findByText('klick')
    expect(within(dialog).queryByRole('link', { name: 'klick' })).toBeNull()
    expect(within(dialog).getByRole('link', { name: 'gut' })).toHaveAttribute(
      'href',
      'https://example.org/',
    )
  })

  test('an image from another host is never loaded; one of this app is', async () => {
    answer(
      '![Logo](https://tracker.example/pixel.png) ![Protokoll](//evil.example/x.png) ' +
        '![Plan](/api/attachments/abc?inline=1)',
    )
    await show()
    const dialog = await screen.findByRole('dialog')
    await within(dialog).findByText('[Bild von außen: Logo]')
    expect(within(dialog).getByText('[Bild von außen: Protokoll]')).toBeInTheDocument()
    const images = dialog.querySelectorAll('img')
    expect([...images].map((img) => img.getAttribute('src'))).toEqual([
      '/api/attachments/abc?inline=1',
    ])
  })

  test('mentions, ticket keys and wiki links stay plain text', async () => {
    answer('Hallo @anna, siehe HC-12 und [[Urlaub]].')
    await show()
    const dialog = await screen.findByRole('dialog')
    const text = await within(dialog).findByText(/Hallo @anna/)
    expect(text).toHaveTextContent('Hallo @anna, siehe HC-12 und [[Urlaub]].')
    expect(within(dialog).queryByRole('link')).toBeNull()
    expect(within(dialog).queryByRole('button', { name: /anna|HC-12/ })).toBeNull()
  })

  test('a cut text says so', async () => {
    answer('Anfang', { truncated: true })
    await show()
    expect(
      await screen.findByText('Die Datei war länger: die Vorschau zeigt nur ihren Anfang.'),
    ).toBeInTheDocument()
  })

  test('a refusal is said in words', async () => {
    mockApi({ 'GET /api/attachments/:id/markdown': apiError(404, 'attachment.not_found') })
    await show()
    expect(await screen.findByText('Diesen Anhang gibt es nicht (mehr).')).toBeInTheDocument()
  })
})

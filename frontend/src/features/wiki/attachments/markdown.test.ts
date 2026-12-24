import { describe, expect, it } from 'vitest'

import type { Attachment } from '@/lib/api'

import { attachmentMarkdown } from './markdown'

function attachment(filename: string, mime: string): Attachment {
  return {
    id: '01890000-0000-7000-8000-000000000001',
    page_id: '01890000-0000-7000-8000-000000000002',
    filename,
    mime,
    size: 10,
    sha256: 'a'.repeat(64),
    no_ai: false,
    version: 1,
    url: '/api/attachments/01890000-0000-7000-8000-000000000001',
    created_at: '2026-12-18T09:00:00Z',
    uploaded_by: { type: 'user', id: '01890000-0000-7000-8000-000000000003' },
  } as Attachment
}

describe('attachmentMarkdown', () => {
  it('shows raster images inline', () => {
    expect(attachmentMarkdown(attachment('logo.png', 'image/png'))).toBe(
      '![logo.png](/api/attachments/01890000-0000-7000-8000-000000000001?inline=1)',
    )
  })

  it('only ever links an HTML file as a download, never as an image or inline', () => {
    const text = attachmentMarkdown(attachment('seite.html', 'text/html'))
    expect(text).toBe('[seite.html](/api/attachments/01890000-0000-7000-8000-000000000001)')
    expect(text).not.toContain('inline')
    expect(text.startsWith('!')).toBe(false)
  })

  it('never inlines SVG either', () => {
    expect(attachmentMarkdown(attachment('logo.svg', 'image/svg+xml'))).not.toContain('inline')
  })
})

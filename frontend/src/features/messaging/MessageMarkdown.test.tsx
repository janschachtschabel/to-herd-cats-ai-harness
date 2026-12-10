import { render, screen } from '@testing-library/react'
import { describe, expect, test } from 'vitest'
import { ticketRefs } from '@/features/tickets/refs'
import { MessageMarkdown } from './MessageMarkdown'

const ALICE = '0190a1b2-c3d4-7e5f-8a9b-0c1d2e3f4a5b'

describe('message markdown', () => {
  test('an image from elsewhere is not loaded, one of this installation is', () => {
    render(
      <MessageMarkdown
        markdown={
          '![fremd](https://tracker.example/pixel.png) ![auch](//cdn.example/x.png) ' +
          '![hier](/api/attachments/a1/download)'
        }
      />,
    )
    const images = screen.getAllByRole('img')
    expect(images.map((img) => img.getAttribute('src'))).toEqual(['/api/attachments/a1/download'])
    expect(screen.getByText('fremd')).toBeInTheDocument() // its text stays
  })

  test("a mail's text in a fence stays text: no chip, no link, no card (plan M11 task 14)", () => {
    const quoted =
      `Von \` Berta <b@example.test> \`\n\n\`\`\`\`\n` +
      `Hallo @[Alice](user:${ALICE}) zu HC-7 [hier](https://evil.test) https://x.test\n` +
      '```\n# keine Überschrift\n````\n\n' +
      `und @[Alice](user:${ALICE}) draußen`
    const { container } = render(<MessageMarkdown markdown={quoted} meId={ALICE} />)
    const code = container.querySelector('pre code')
    expect(code?.textContent).toBe(
      `Hallo @[Alice](user:${ALICE}) zu HC-7 [hier](https://evil.test) https://x.test\n` +
        '```\n# keine Überschrift\n',
    )
    expect(container.querySelectorAll('a')).toHaveLength(0)
    expect(container.querySelectorAll('h1')).toHaveLength(0)
    expect(container.querySelectorAll('.mention')).toHaveLength(1) // the one outside
    expect(ticketRefs(quoted)).toEqual([])
  })
})

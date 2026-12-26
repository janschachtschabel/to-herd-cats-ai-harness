import { render, screen } from '@testing-library/react'
import '@/lib/i18n'
import { expect, test } from 'vitest'
import { PriorityMark } from './parts'

test('a list names a priority only when it is not the usual one', () => {
  const { container, rerender } = render(<PriorityMark priority="normal" />)
  expect(container).toBeEmptyDOMElement()
  rerender(<PriorityMark priority="high" />)
  expect(screen.getByText('Hoch')).toBeInTheDocument()
  rerender(<PriorityMark priority="low" />)
  expect(screen.getByText('Niedrig')).toBeInTheDocument()
})

import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { AuthorPicture } from './AuthorPicture'

test('a person shows initials, agents and mails a sign; all of it is decoration', () => {
  const at = { id: 'x', photo_tag: null }
  const { container, rerender } = render(
    <AuthorPicture author={{ ...at, type: 'user' }} name="Lea Löwe" />,
  )
  expect(container).toHaveTextContent('LL')
  expect(container.firstElementChild).toHaveAttribute('aria-hidden')
  rerender(<AuthorPicture author={{ ...at, type: 'agent' }} name="Hilda" />)
  expect(container.querySelector('.lucide-bot')).not.toBeNull()
  rerender(<AuthorPicture author={null} name="E-Mail-Eingang" />)
  expect(container.querySelector('.lucide-mail')).not.toBeNull()
  expect(container.firstElementChild).toHaveAttribute('aria-hidden')
})

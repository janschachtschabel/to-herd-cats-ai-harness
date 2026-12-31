import { expect, test } from 'vitest'
import { fitting } from './items'
import samples from './words.samples.json'

// The same file holds the server to it (`backend/tests/test_board_words.py`): words that come
// back other than they were sent would look like somebody else's.
test.each(samples)('$raw is kept as the server keeps it', ({ raw, lines, line }) => {
  expect(fitting('note', raw)).toBe(lines)
  expect(fitting('frame', raw)).toBe(line)
})

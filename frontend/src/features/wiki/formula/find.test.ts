import { expect, test } from 'vitest'
import { formulasIn, type Piece } from './find'

/** `a|b` pieces: code in backticks. */
const pieces = (...parts: string[]): Piece[] =>
  parts.map((part) =>
    part.startsWith('`') ? { text: part.slice(1), code: true } : { text: part, code: false },
  )

test('code between two $ is a formula', () => {
  expect(formulasIn(pieces('Es gilt $', '`x^2', '$.'))).toEqual([1])
})

test('money, plain code and code with a $ on one side are none', () => {
  expect(formulasIn(pieces('5 $ und 10 $'))).toEqual([])
  expect(formulasIn(pieces('5 $ ', '`x', ' $'))).toEqual([])
  expect(formulasIn(pieces('$', '`x', ' und 10 $'))).toEqual([])
  expect(formulasIn(pieces('$', '` ', '$'))).toEqual([])
})

test('a $ belongs to one formula only', () => {
  expect(formulasIn(pieces('$', '`a', '$', '`b', '$'))).toEqual([1])
  expect(formulasIn(pieces('$', '`a', '$$', '`b', '$'))).toEqual([1, 3])
})

test('the three pieces look alike, and nothing else stands between them', () => {
  const [a, b, c] = pieces('$', '`x', '$')
  expect(formulasIn([{ ...a!, marks: 'bold' }, b!, c!])).toEqual([])
  expect(formulasIn([a!, null, b!, c!])).toEqual([])
})

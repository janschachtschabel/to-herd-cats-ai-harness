import { describe, expect, test } from 'vitest'
import { parsePrices, pricesText } from './form'

describe('prices per model (Task 7: K9)', () => {
  test('one line per model, a decimal comma counts as a point', () => {
    expect(parsePrices('gpt-6 2,50 10\n\n  small 0.1 0.4 ')).toEqual({
      'gpt-6': { input: '2.50', output: '10' },
      small: { input: '0.1', output: '0.4' },
    })
  })

  test('a line that does not read keeps its words, so the server refuses it', () => {
    expect(parsePrices('gpt-6 2,50')).toEqual({ 'gpt-6': { input: '2.50', output: 'gpt-6 2,50' } })
    expect(parsePrices('gpt-6 1 2 3')['gpt-6']?.output).toBe('gpt-6 1 2 3')
  })

  test('stored prices read back as the field shows them', () => {
    const text = pricesText({ 'gpt-6': { input: '2.5', output: '10' } })
    expect(text).toBe('gpt-6 2.5 10')
    expect(parsePrices(text)).toEqual({ 'gpt-6': { input: '2.5', output: '10' } })
  })
})

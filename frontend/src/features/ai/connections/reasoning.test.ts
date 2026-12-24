import { describe, expect, test } from 'vitest'
import type { Connection } from '../display'
import { connectionValues, createBody, newConnectionValues, updateBody } from './form'

const stored = (extra_body: Record<string, unknown>): Connection =>
  ({
    id: 'c1',
    name: 'OpenAI',
    kind: 'openai',
    base_url: 'https://api.openai.com/v1',
    secret: { set: true, kind: 'enc' },
    models: ['gpt-6-luna'],
    prices: {},
    data_location: 'external',
    purpose: 'chat',
    param_family: 'max_completion_tokens',
    extra_body,
    max_concurrency: 4,
    requests_per_minute: 60,
    enabled: true,
    version: 3,
  }) as unknown as Connection

describe('the reasoning effort of a connection (sent as extra_body.reasoning_effort)', () => {
  test('a new connection sends the chosen effort, none chosen sends nothing', () => {
    const values = { ...newConnectionValues(), name: 'OpenAI', reasoning_effort: 'none' }
    expect(createBody(values).extra_body).toEqual({ reasoning_effort: 'none' })
    expect(createBody(newConnectionValues()).extra_body).toEqual({})
  })

  test('the stored effort is shown and the other fields of extra_body are kept', () => {
    const values = connectionValues(stored({ verbosity: 'low', reasoning_effort: 'high' }))
    expect(values.reasoning_effort).toBe('high')
    expect(updateBody({ ...values, reasoning_effort: 'none' }, 3).extra_body).toEqual({
      reasoning_effort: 'none',
      verbosity: 'low',
    })
    expect(updateBody({ ...values, reasoning_effort: '' }, 3).extra_body).toEqual({
      verbosity: 'low',
    })
  })

  test('the row as opened reads back as itself, whatever the order of its keys', () => {
    const one = updateBody(
      connectionValues(stored({ verbosity: 'low', reasoning_effort: 'low' })),
      3,
    )
    const other = updateBody(
      connectionValues(stored({ reasoning_effort: 'low', verbosity: 'low' })),
      3,
    )
    expect(JSON.stringify(one.extra_body)).toBe(JSON.stringify(other.extra_body))
    expect(Object.keys(one.extra_body ?? {})).toEqual(['reasoning_effort', 'verbosity'])
  })

  test('an effort that is no text stays as it was stored', () => {
    const values = connectionValues(stored({ reasoning_effort: { effort: 'low' } }))
    expect(values.reasoning_effort).toBe('')
    expect(updateBody(values, 3).extra_body).toEqual({ reasoning_effort: { effort: 'low' } })
  })
})

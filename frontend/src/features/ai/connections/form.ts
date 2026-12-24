import type { Schemas } from '@/lib/api'
import type { Connection, ConnectionKind, DataLocation, ParamFamily, Purpose } from '../display'

/** How the secret is given: kept as stored, a new value (stored encrypted), the name
 *  of an environment variable (`HERD_AI_…`), or removed. It is never shown again. */
export type SecretMode = 'keep' | 'value' | 'env' | 'none'

export interface ConnectionValues {
  name: string
  kind: ConnectionKind
  base_url: string
  secretMode: SecretMode
  secretValue: string
  secretEnv: string
  /** One model per line (or separated by commas); the first is the standard model. */
  models: string
  /** One model per line with its price per million tokens in euros, input then output:
   *  `gpt-6 2,50 10` (Task 7's K9). Empty: no prices, usage shows no costs. */
  prices: string
  data_location: DataLocation
  purpose: Purpose
  /** Empty: the backend picks the family that fits the kind (creation only). */
  param_family: ParamFamily | ''
  /** Sent as `extra_body.reasoning_effort`; empty: the provider's default. */
  reasoning_effort: string
  /** The rest of the stored `extra_body`, kept as it was. */
  other_body: Record<string, unknown>
  max_concurrency: number
  requests_per_minute: number
  enabled: boolean
}

/** Efforts offered in the form; a stored one outside the list is shown as it is. */
export const REASONING_EFFORTS = ['none', 'low', 'medium', 'high'] as const

export function newConnectionValues(): ConnectionValues {
  return {
    name: '',
    kind: 'openai',
    base_url: '',
    secretMode: 'value',
    secretValue: '',
    secretEnv: '',
    models: '',
    prices: '',
    data_location: 'external',
    purpose: 'chat',
    param_family: '',
    reasoning_effort: '',
    other_body: {},
    max_concurrency: 4,
    requests_per_minute: 60,
    enabled: true,
  }
}

export function connectionValues(connection: Connection): ConnectionValues {
  const { reasoning_effort: effort, ...rest } = connection.extra_body ?? {}
  const shown = typeof effort === 'string'
  return {
    name: connection.name,
    kind: connection.kind,
    base_url: connection.base_url,
    secretMode: 'keep',
    secretValue: '',
    secretEnv: '',
    models: connection.models.join('\n'),
    prices: pricesText(connection.prices),
    data_location: connection.data_location,
    purpose: connection.purpose,
    param_family: connection.param_family,
    reasoning_effort: shown ? effort : '',
    other_body: shown || effort === undefined ? rest : { ...rest, reasoning_effort: effort },
    max_concurrency: connection.max_concurrency,
    requests_per_minute: connection.requests_per_minute,
    enabled: connection.enabled,
  }
}

export function parseModels(text: string): string[] {
  return text
    .split(/[\n,]/)
    .map((model) => model.trim())
    .filter((model) => model !== '')
}

/** The stored prices as the field shows them, one model per line. */
export function pricesText(prices: Connection['prices']): string {
  return Object.entries(prices)
    .map(([model, price]) => `${model} ${price.input} ${price.output}`)
    .join('\n')
}

/** The field's lines as prices; a decimal comma counts as a point. A line that is not
 *  `<model> <input> <output>` keeps its words as the price, which the server refuses
 *  for that model (422 on `prices`), so nothing typed is lost silently. */
export function parsePrices(text: string): Record<string, Schemas['Price-Input']> {
  const prices: Record<string, Schemas['Price-Input']> = {}
  for (const line of text.split('\n')) {
    const [model, input = '', output = '', ...rest] = line.trim().split(/\s+/)
    if (!model) continue
    const amount = (word: string) => word.replace(',', '.')
    prices[model] = {
      input: amount(input) || line.trim(),
      output: rest.length > 0 ? line.trim() : amount(output) || line.trim(),
    }
  }
  return prices
}

function secretOf(values: ConnectionValues): Schemas['SecretIn'] | null | undefined {
  switch (values.secretMode) {
    case 'value':
      return values.secretValue === '' ? undefined : { value: values.secretValue }
    case 'env':
      return { env: values.secretEnv.trim() }
    case 'none':
      return null
    case 'keep':
      return undefined
  }
}

/** Whether `typed` leads to another server than `stored` (scheme, host or port): the
 *  stored key does not go there, so it has to be given again (audit AU7-7). An address
 *  not finished yet leads nowhere. */
export function movesServer(stored: string, typed: string): boolean {
  if (!URL.canParse(stored) || !URL.canParse(typed.trim())) return false
  return new URL(stored).origin !== new URL(typed.trim()).origin
}

/** The `extra_body` the form sends: the kept fields and the effort, keys in order, so
 *  the row as opened reads back as itself (`useOpenedRow` compares bodies as JSON). */
export function extraBodyOf(values: ConnectionValues): Record<string, unknown> {
  const body: Record<string, unknown> = { ...values.other_body }
  if (values.reasoning_effort) body.reasoning_effort = values.reasoning_effort
  return Object.fromEntries(Object.entries(body).sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)))
}

const numbers = (values: ConnectionValues) => ({
  max_concurrency: values.max_concurrency,
  requests_per_minute: values.requests_per_minute,
})

export function createBody(values: ConnectionValues): Schemas['ConnectionCreate'] {
  const models = parseModels(values.models)
  const secret = secretOf(values)
  return {
    name: values.name.trim(),
    kind: values.kind,
    base_url: values.base_url.trim() || null,
    ...(secret !== undefined && { secret }),
    models: models.length > 0 ? models : null,
    prices: parsePrices(values.prices),
    data_location: values.data_location,
    purpose: values.purpose,
    param_family: values.param_family || null,
    extra_body: extraBodyOf(values),
    enabled: values.enabled,
    ...numbers(values),
  }
}

export function updateBody(values: ConnectionValues, version: number): Schemas['ConnectionUpdate'] {
  const secret = secretOf(values)
  return {
    name: values.name.trim(),
    base_url: values.base_url.trim(),
    ...(secret !== undefined && { secret }),
    models: parseModels(values.models),
    prices: parsePrices(values.prices),
    data_location: values.data_location,
    purpose: values.purpose,
    ...(values.param_family && { param_family: values.param_family }),
    extra_body: extraBodyOf(values),
    enabled: values.enabled,
    ...numbers(values),
    version,
  }
}

/** The form field of a body path (`secret.value` → `secretValue`). */
export function fieldOf(path: string): string {
  if (path.startsWith('secret')) return path.endsWith('env') ? 'secretEnv' : 'secretValue'
  if (path.startsWith('models')) return 'models'
  if (path.startsWith('prices')) return 'prices'
  if (path.startsWith('extra_body')) return 'reasoning_effort'
  return path.split('.')[0] ?? path
}

import { allowedUri } from '@collab/schema.mjs'

const SCHEME = /^[a-z][a-z0-9+.-]*:/i
const HOST_AND_PORT = /^[^/?#:]+:\d+(?:[/?#]|$)/
const EMAIL = /^[^\s@/:]+@[^\s@/:]+$/

/** What a person typed as an address, as a link takes it: `example.org` gets
 *  `https://`, an e-mail address `mailto:`; null when it is no address the page view
 *  would follow (`javascript:`, a sentence). */
export function webAddress(typed: string): string | null {
  const value = typed.trim()
  if (!value || /\s/.test(value)) return null
  if (/^[/#]/.test(value)) return value
  if (EMAIL.test(value)) return `mailto:${value}`
  const address = SCHEME.test(value) && !HOST_AND_PORT.test(value) ? value : `https://${value}`
  return allowedUri(address) && URL.canParse(address) ? address : null
}

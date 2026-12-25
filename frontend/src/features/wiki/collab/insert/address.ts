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
  if (/^(?:#|\/(?!\/))/.test(value)) return value
  if (EMAIL.test(value)) return `mailto:${value}`
  const complete = SCHEME.test(value) && !HOST_AND_PORT.test(value)
  // A word alone is no address yet, unless it names a port or this computer.
  const host = value.split(/[/?#]/, 1)[0]!
  if (!complete && !/.\../.test(host) && !/^localhost$|:\d+$/i.test(host)) return null
  const address = complete ? value : `https://${value}`
  if (!allowedUri(address) || !URL.canParse(address)) return null
  return new URL(address).href.toLowerCase() === 'mailto:' ? null : address
}

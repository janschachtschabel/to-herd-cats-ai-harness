import type { DraftPerson, MailAddress } from './queries'

/** An address as she reads it: always the address itself, the name before it when
 *  there is one (a name alone could be anyone's). */
export function addressText(person: MailAddress | DraftPerson): string {
  const name = person.name?.trim()
  return name && name !== person.address ? `${name} <${person.address}>` : person.address
}

export function addressList(people: readonly (MailAddress | DraftPerson)[]): string {
  return people.map(addressText).join(', ')
}

const PLAIN = /^[^\s<>@,]+@[^\s<>@,]+$/
const NAMED = /^(.*?)\s*<([^\s<>@,]+@[^\s<>@,]+)>$/

/** Recipients typed as „Ada <ada@example.com>, bob@example.com“, split at the commas
 *  outside quotes and angle brackets; `invalid` names what reads as no address (the
 *  server judges every address again). */
export function parseAddresses(text: string): { people: DraftPerson[]; invalid: string[] } {
  const people: DraftPerson[] = []
  const invalid: string[] = []
  for (const part of splitOutside(text)) {
    const value = part.trim()
    if (!value) continue
    const named = NAMED.exec(value)
    if (named) {
      const name = named[1]!.trim().replace(/^"(.*)"$/, '$1')
      people.push({ name, address: named[2]! })
    } else if (PLAIN.test(value)) people.push({ name: '', address: value })
    else invalid.push(value)
  }
  return { people, invalid }
}

function splitOutside(text: string): string[] {
  const parts: string[] = []
  let current = ''
  let quoted = false
  let angled = false
  for (const char of text) {
    if (char === '"') quoted = !quoted
    else if (char === '<') angled = true
    else if (char === '>') angled = false
    if ((char === ',' || char === ';') && !quoted && !angled) {
      parts.push(current)
      current = ''
    } else current += char
  }
  parts.push(current)
  return parts
}

import { expect, test } from 'vitest'
import { webAddress } from './address'

test.each([
  ['https://example.org/a?b=c#d', 'https://example.org/a?b=c#d'],
  [' http://example.org ', 'http://example.org'],
  ['example.org', 'https://example.org'],
  ['www.example.org/pfad', 'https://www.example.org/pfad'],
  ['localhost:8080/x', 'https://localhost:8080/x'],
  ['anna@example.org', 'mailto:anna@example.org'],
  ['mailto:anna@example.org', 'mailto:anna@example.org'],
  ['/spaces/1', '/spaces/1'],
  ['', null],
  ['ein Satz', null],
  ['javascript:alert(1)', null],
  ['JavaScript:alert(1)', null],
  ['data:text/html,x', null],
  ['https://', null],
  ['//example.org', null],
  ['mailto:', null],
  ['Handbuch', null],
  ['http://intranet/x', 'http://intranet/x'],
  ['localhost', 'https://localhost'],
])('%s becomes %s', (typed, address) => expect(webAddress(typed)).toBe(address))

import { QueryClient } from '@tanstack/react-query'
import { describe, expect, test } from 'vitest'
import { makeDriveLink } from '@/test/drive'
import { driveKeys } from '../keys'
import { knowsFolderLink } from './offer'

function withLinks(kinds: Array<'file' | 'folder'>): QueryClient {
  const client = new QueryClient()
  client.setQueryData([...driveKeys.links, 'page', 'p1'], {
    pages: [{ items: kinds.map((kind) => makeDriveLink({ kind })), next_cursor: null }],
    pageParams: [null],
  })
  return client
}

describe('knowsFolderLink (review M11 R7-5)', () => {
  test('a loaded folder link offers the search, files alone do not', () => {
    expect(knowsFolderLink(new QueryClient())).toBe(false)
    expect(knowsFolderLink(withLinks(['file']))).toBe(false)
    expect(knowsFolderLink(withLinks(['file', 'folder']))).toBe(true)
  })
})

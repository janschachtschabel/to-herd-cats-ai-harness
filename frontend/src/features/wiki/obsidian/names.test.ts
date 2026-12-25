import { expect, test } from 'vitest'
import type { TreeNode } from '@/lib/api'
import { readPageLink } from './links'
import { pageNamed, pageNames } from './names'

const node = (id: string, title: string, parent_id: string | null = null) =>
  ({ id, title, parent_id, path: `p/${id}` }) as TreeNode

const names = pageNames([
  node('a', 'Projekte'),
  node('b', 'Frage: Was?', 'a'),
  node('c', 'C#'),
  node('d', 'Ein|Aus'),
  node('e', 'Bär'),
  node('f', 'Frage Was'),
])

test('a page is found by title, file name and folder', () => {
  expect(pageNamed('frage: was?', names)).toBe('p/b')
  expect(pageNamed('Frage Was', names)).toBe('p/f')
  expect(pageNamed('Projekte/Frage Was', names)).toBe('p/b')
  expect(pageNamed('../Projekte/Frage Was.md', names)).toBe('p/b')
  expect(pageNamed('Woanders/C#', names)).toBe('p/c')
  expect(pageNamed('Ba\u0308r', names)).toBe('p/e')
  expect(pageNamed('Nichts', names)).toBeUndefined()
})

test('a title with a sign of the notation is still a title', () => {
  expect(readPageLink('C#', names)).toEqual({ words: 'C#', href: 'wiki:p%2Fc' })
  expect(readPageLink('Ein|Aus', names)).toEqual({ words: 'Ein|Aus', href: 'wiki:p%2Fd' })
  expect(readPageLink('C#|Sprache', names)).toEqual({ words: 'Sprache', href: 'wiki:p%2Fc' })
  expect(readPageLink('Bär#Teil#Unter', names)).toEqual({
    words: 'Bär > Teil > Unter',
    href: 'wiki:p%2Fe#unter',
  })
  expect(readPageLink('Neu|Wort', names)).toEqual({ words: 'Wort', href: 'wiki-missing:Neu' })
  expect(readPageLink('Bär#^x-1', names).href).toBe('wiki:p%2Fe#%5Ex-1')
})

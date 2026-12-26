import { expect, test } from 'vitest'
import type { TreeNode } from '@/lib/api'
import { readPageLink } from './links'
import { pageNamed, pageNames } from './names'
import { numberedStem, stemOf } from './stem'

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

test('pages whose file names are one are found by the number the vault gives them', () => {
  const alike = pageNames([
    node('3', 'Soll|Ist'),
    node('2', 'Soll/Ist'),
    node('1', 'Soll Ist'),
    node('4', 'Unter', '2'),
    node('6', 'Plan', '1'),
    node('5', 'Plan', '1'),
  ])
  expect(pageNamed('Soll Ist', alike)).toBe('p/1')
  expect(pageNamed('Soll Ist 2', alike)).toBe('p/2') // the older one, as on the server
  expect(pageNamed('Soll Ist 3', alike)).toBe('p/3')
  expect(pageNamed('Soll Ist 2/Unter', alike)).toBe('p/4')
  expect(pageNamed('Soll Ist/Plan 2', alike)).toBe('p/6')
})

test('a file is named as the server names it', () => {
  expect(['.x.', 'a: b?', 'con', '???', 'Ä'.repeat(150)].map(stemOf)).toEqual([
    'x',
    'a b',
    'con_',
    'Seite',
    'Ä'.repeat(100),
  ])
  expect(numberedStem('Ä'.repeat(100), 2)).toBe(`${'Ä'.repeat(99)} 2`)
})

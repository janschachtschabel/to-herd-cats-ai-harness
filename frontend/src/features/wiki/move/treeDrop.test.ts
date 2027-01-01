import { describe, expect, test } from 'vitest'
import type { TreeNode } from '@/lib/api'
import { dropAt, pathAfter, placeOf, sideAt } from './treeDrop'

function node(id: string, parent: TreeNode | null, sort_order: number): TreeNode {
  return {
    id,
    parent_id: parent?.id ?? null,
    title: id,
    slug: id,
    path: parent ? `${parent.path}/${id}` : id,
    status: 'published',
    sort_order,
    tags: [],
    review_due: false,
    is_template: false,
  }
}
const a = node('a', null, 0)
const b = node('b', null, 1)
const c = node('c', null, 2)
const a1 = node('a1', a, 0)
const a2 = node('a2', a, 1)
const deep = node('deep', a1, 0)
const memory = node('_agenten', null, 3)
const nodes = [a, b, c, a1, a2, deep, memory]
const shut = { open: false }

describe('where a dragged page goes', () => {
  test('the edges of a row mean beside it, its middle below it', () => {
    expect([0, 0.2, 0.5, 0.8, 1].map(sideAt)).toEqual([
      'before',
      'before',
      'into',
      'after',
      'after',
    ])
  })

  test('onto a page: below it, as the last', () => {
    expect(dropAt(nodes, 'c', { id: 'a', side: 'into' }, shut)).toEqual({
      parent_id: 'a',
      position: 2,
    })
  })

  test('between two pages, counted without the page itself', () => {
    expect(dropAt(nodes, 'a', { id: 'c', side: 'before' }, shut)).toEqual({
      parent_id: null,
      position: 1,
    })
    expect(dropAt(nodes, 'c', { id: 'a2', side: 'before' }, shut)).toEqual({
      parent_id: 'a',
      position: 1,
    })
  })

  test('the lower edge of an open branch is its first place', () => {
    expect(dropAt(nodes, 'c', { id: 'a', side: 'after' }, { open: true })).toEqual({
      parent_id: 'a',
      position: 0,
    })
    expect(dropAt(nodes, 'c', { id: 'a', side: 'after' }, shut)).toEqual({
      parent_id: null,
      position: 1,
    })
  })

  test('never into itself, below itself, where it stands, nor among the agents’ memory', () => {
    expect(dropAt(nodes, 'a', { id: 'a', side: 'into' }, shut)).toBeNull()
    expect(dropAt(nodes, 'a', { id: 'deep', side: 'after' }, shut)).toBeNull()
    expect(dropAt(nodes, 'b', { id: 'a', side: 'after' }, shut)).toBeNull()
    expect(dropAt(nodes, 'b', { id: 'c', side: 'before' }, shut)).toBeNull()
    expect(dropAt(nodes, 'a2', { id: 'a', side: 'into' }, shut)).toBeNull()
    expect(dropAt(nodes, 'a', { id: '_agenten', side: 'into' }, shut)).toBeNull()
    expect(dropAt(nodes, '_agenten', { id: 'a', side: 'into' }, shut)).toBeNull()
  })

  test('where a page stands now, to put it back', () => {
    expect(placeOf(nodes, 'a2')).toEqual({ parent_id: 'a', position: 1 })
    expect(placeOf(nodes, 'b')).toEqual({ parent_id: null, position: 1 })
  })

  test('the page one is on keeps being the one shown when it or one above it moved', () => {
    expect(pathAfter('a', 'b/a', 'a')).toBe('b/a')
    expect(pathAfter('a', 'b/a', 'a/a1/deep')).toBe('b/a/a1/deep')
    expect(pathAfter('a', 'b/a', 'about')).toBeNull()
    expect(pathAfter('a', 'a', 'a')).toBeNull()
  })
})

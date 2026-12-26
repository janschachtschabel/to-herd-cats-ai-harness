// The names a wiki link may call a page by: its title, the file name an Obsidian vault
// has for it, and the folders before it (`Projekte/Kranich`).
import type { TreeNode } from '@/lib/api'
import { numberedStem, stemOf } from './stem'

const key = (name: string) => name.normalize('NFC').trim().toLowerCase()

/** The path of every page's file in the vault, numbered as the server does (`VaultTree`):
 *  of pages of one name in a folder the oldest has it bare. */
function vaultPaths(nodes: readonly TreeNode[]): Map<string, string> {
  const ids = new Set(nodes.map((node) => node.id))
  const below = new Map<string | null, TreeNode[]>()
  for (const node of nodes) {
    const parent = node.parent_id && ids.has(node.parent_id) ? node.parent_id : null
    const siblings = below.get(parent)
    if (siblings) siblings.push(node)
    else below.set(parent, [node])
  }
  const paths = new Map<string, string>()
  const todo: [parent: string | null, folder: string][] = [[null, '']]
  for (let next = todo.pop(); next; next = todo.pop()) {
    const [parent, folder] = next
    const taken = new Set<string>()
    const siblings = below.get(parent) ?? []
    for (const node of siblings.sort((a, b) => (a.id < b.id ? -1 : 1))) {
      const stem = stemOf(node.title)
      let name = stem
      for (let n = 2; taken.has(key(name)); n += 1) name = numberedStem(stem, n)
      taken.add(key(name))
      paths.set(node.id, folder + name)
      todo.push([node.id, `${folder}${name}/`])
    }
  }
  return paths
}

/** Every name of a page → its path; a title wins over a file name. */
export function pageNames(nodes: readonly TreeNode[]): Map<string, string> {
  const names = new Map(nodes.map((node) => [key(node.title), node.path]))
  const paths = vaultPaths(nodes)
  for (const node of nodes) {
    const path = paths.get(node.id)!
    for (const name of [key(path.slice(path.lastIndexOf('/') + 1)), key(path)])
      if (!names.has(name)) names.set(name, node.path)
  }
  return names
}

/** The path of the page a link names, by its whole name, else by the last part of it. */
export function pageNamed(target: string, names: Map<string, string>): string | undefined {
  const name = key(target.replace(/\.md$/i, '').replace(/^(\.{0,2}\/)+/, ''))
  return names.get(key(target)) ?? names.get(name) ?? names.get(name.replace(/^.*\//, ''))
}

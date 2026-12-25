// The names a wiki link may call a page by: its title, the file name an Obsidian vault
// has for it, and the folders before it (`Projekte/Kranich`).
import type { TreeNode } from '@/lib/api'

const FORBIDDEN = /[\p{Cc}\\/:*?"<>|#^[\]\s]+/gu

const key = (name: string) => name.normalize('NFC').trim().toLowerCase()

/** As the server names the page's file (`wiki/vault/names.stem_of`). */
const stem = (title: string) => title.normalize('NFC').replace(FORBIDDEN, ' ').trim()

/** Every name of a page → its path; a title wins over a file name. */
export function pageNames(nodes: readonly TreeNode[]): Map<string, string> {
  const names = new Map(nodes.map((node) => [key(node.title), node.path]))
  const byId = new Map(nodes.map((node) => [node.id, node]))
  const folders = new Map<string, string>()
  const inVault = (node: TreeNode): string => {
    const known = folders.get(node.id)
    if (known !== undefined) return known
    const parent = node.parent_id ? byId.get(node.parent_id) : undefined
    const path = parent ? `${inVault(parent)}/${stem(node.title)}` : stem(node.title)
    folders.set(node.id, path)
    return path
  }
  for (const node of nodes) {
    for (const name of [key(stem(node.title)), key(inVault(node))])
      if (!names.has(name)) names.set(name, node.path)
  }
  return names
}

/** The path of the page a link names, by its whole name, else by the last part of it. */
export function pageNamed(target: string, names: Map<string, string>): string | undefined {
  const name = key(target.replace(/\.md$/i, '').replace(/^(\.{0,2}\/)+/, ''))
  return names.get(key(target)) ?? names.get(name) ?? names.get(name.replace(/^.*\//, ''))
}

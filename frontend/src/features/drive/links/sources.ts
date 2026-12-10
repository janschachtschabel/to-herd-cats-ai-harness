import { useDriveAccounts, useDriveLinks, useSpaceDriveAccount, type DriveLink } from '../queries'
import type { DriveAbilities } from '../abilities'
import { spaceTarget, type DriveTarget } from '../target'

/** Where a file to attach comes from: one of her own connections (`drive.connect`),
 *  the space's (`drive.moderate`: all of it), or a folder linked in this space through
 *  the space's connection (anyone who may edit the target: only what lies below). */
export type Source =
  | { kind: 'own'; key: string; accountId: string; label: string }
  | { kind: 'space'; key: string; accountId: string; label: string }
  | { kind: 'folder'; key: string; accountId: string; link: DriveLink }

/** The sources open to her for `target`, her own first; only active connections. The
 *  folders are those `folders` names (the target's own) and those linked on the space
 *  itself, each once. */
export function useSources(
  target: DriveTarget,
  abilities: DriveAbilities,
  folders: DriveLink[],
): { isPending: boolean; items: Source[] } {
  const accounts = useDriveAccounts({ enabled: abilities.connect })
  const space = useSpaceDriveAccount(target.spaceId, { enabled: abilities.read })
  const onSpace = useDriveLinks(spaceTarget(target.spaceId))
  const items: Source[] = []
  if (abilities.connect) {
    for (const account of accounts.data ?? []) {
      if (account.ownership !== 'person' || account.state !== 'active') continue
      items.push({
        kind: 'own',
        key: `own:${account.id}`,
        accountId: account.id,
        label: account.label,
      })
    }
  }
  const spaceAccount = space.data?.state === 'active' ? space.data : null
  if (spaceAccount) {
    if (abilities.moderate) {
      items.push({
        kind: 'space',
        key: `space:${spaceAccount.id}`,
        accountId: spaceAccount.id,
        label: spaceAccount.label,
      })
    }
    const seen = new Set<string>()
    const linked = [
      ...folders,
      ...(target.kind === 'space'
        ? []
        : onSpace.items.filter((l) => l.kind === 'folder' && l.via_space)),
    ]
    for (const link of linked) {
      if (seen.has(link.id)) continue
      seen.add(link.id)
      items.push({ kind: 'folder', key: `folder:${link.id}`, accountId: spaceAccount.id, link })
    }
  }
  const isPending = (abilities.connect && accounts.isPending) || (abilities.read && space.isPending)
  return { isPending, items }
}

import { useState, type ReactNode } from 'react'
import type { DriveItem, DriveLink } from '../queries'
import { ItemList, Trail } from './ItemList'
import { useFolderChildren } from './queries'

/** How deep one walks into a linked folder (the server's `MAX_PATH`). */
export const MAX_DEPTH = 5

/** What lies in a linked folder, walked into folder by folder (at most five down),
 *  each step checked at Google; `actions` per item (attach it, take it over). At the
 *  deepest level folders are no buttons: they open at Google (review M11 R7-3). */
export function FolderBrowser({
  link,
  actions,
}: {
  link: DriveLink
  actions?: (item: DriveItem) => ReactNode
}) {
  const [steps, setSteps] = useState<{ id: string; name: string }[]>([])
  const listed = useFolderChildren(
    link.id,
    steps.map((step) => step.id),
  )
  return (
    <div className="flex flex-col gap-2">
      <Trail start={link.title} steps={steps} onBack={(depth) => setSteps(steps.slice(0, depth))} />
      <ItemList
        listed={listed}
        onOpenFolder={
          steps.length < MAX_DEPTH
            ? (folder) => setSteps([...steps, { id: folder.id, name: folder.name }])
            : undefined
        }
        actions={actions}
      />
    </div>
  )
}

import type { ReactNode } from 'react'
import { docUrl, type DocName } from './docs'

/** A link to one of the project's documents (`DOCS`), opened in a new tab. */
export function HelpLink({
  doc,
  anchor,
  children,
}: {
  doc: DocName
  anchor?: string
  children: ReactNode
}) {
  return (
    <a
      href={docUrl(doc, anchor)}
      target="_blank"
      rel="noreferrer noopener"
      className="underline underline-offset-2 hover:text-foreground"
    >
      {children}
    </a>
  )
}

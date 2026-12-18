import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { docLanguage, docUrl, type AnchorName, type DocName } from './docs'

/** A link to one of the project's documents (`DOCS`) in the reader's language, opened
 *  in a new tab. */
export function HelpLink({
  doc,
  anchor,
  children,
}: {
  doc: DocName
  anchor?: AnchorName
  children: ReactNode
}) {
  const { i18n } = useTranslation()
  return (
    <a
      href={docUrl(doc, docLanguage(i18n.language), anchor)}
      target="_blank"
      rel="noreferrer noopener"
      className="underline underline-offset-2 hover:text-foreground"
    >
      {children}
    </a>
  )
}

import { ChevronRight } from 'lucide-react'
import { Children, type ReactNode } from 'react'

/** The way up from a page: links to what it lies in (`children`, each a link), then the
 *  page itself, which is no link. */
export function Breadcrumbs({
  label,
  current,
  children,
}: {
  label: string
  current: ReactNode
  children?: ReactNode
}) {
  return (
    <nav aria-label={label} className="min-w-0 text-sm text-muted-foreground">
      <ol className="flex flex-wrap items-center gap-1 [&_a]:hover:text-foreground [&_a]:hover:underline">
        {Children.toArray(children).map((link, i) => (
          <li key={i} className="flex min-w-0 items-center gap-1">
            {link}
            <ChevronRight aria-hidden className="size-3.5 shrink-0" />
          </li>
        ))}
        <li aria-current="page" className="min-w-0 break-words text-foreground">
          {current}
        </li>
      </ol>
    </nav>
  )
}

import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { Breadcrumbs } from '@/features/shared/Breadcrumbs'
import type { WikiPage } from '@/lib/api'
import { Formula } from './formula/Formula'
import type { Heading } from './headings'
import { ancestorsOf } from './tree'
import { useWiki } from './WikiContext'

/** The pages above this one, each a link. */
export function PageTrail({ page }: { page: WikiPage }) {
  const { t } = useTranslation()
  const { space, nodes } = useWiki()
  const chain = ancestorsOf(nodes, page.id)
  return (
    <div className="mb-2">
      <Breadcrumbs label={t('wiki.page.breadcrumbs')} current={page.title}>
        {chain.map((node) => (
          <Link
            key={node.id}
            to="/spaces/$spaceId/p/$"
            params={{ spaceId: space.id, _splat: node.path }}
            activeOptions={{ exact: true }}
          >
            {node.title}
          </Link>
        ))}
      </Breadcrumbs>
    </div>
  )
}

/** h1–h3 of the page as in-page links; nothing for fewer than two headings. */
export function TableOfContents({ headings }: { headings: Heading[] }) {
  const { t } = useTranslation()
  if (headings.length < 2) return null
  return (
    <nav aria-labelledby="toc-heading" className="text-sm">
      <h3 id="toc-heading" className="mb-2 font-semibold">
        {t('wiki.page.toc')}
      </h3>
      <ul className="-mx-1 flex flex-col gap-1 overflow-x-clip px-1">
        {headings.map((heading, i) => (
          <li
            key={`${heading.id}-${i}`}
            style={{ paddingInlineStart: `${(heading.level - 1) * 12}px` }}
          >
            <a
              href={`#${heading.id}`}
              className="text-muted-foreground hover:text-foreground hover:underline"
            >
              {heading.parts.map((part, at) =>
                typeof part === 'string' ? part : <Formula key={at} latex={part.latex} />,
              )}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}

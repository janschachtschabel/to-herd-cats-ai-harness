// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/wiki/MarkdownContent.tsx
import { Link } from '@tanstack/react-router'
import type { ComponentPropsWithoutRef, ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ScrollablePre, ScrollableTable } from '@/features/shared/scrollable'
import { Formula } from './formula/Formula'
import { remarkFormulas } from './formula/remarkFormulas'
import { InLink } from './inLink'
import { headingId, resolveWikiLinks, safeUrl } from './markdown'
import { PageImage } from './PageImage'

const WIKI = 'wiki:'
const MISSING = 'wiki-missing:'

function urlTransform(url: string): string {
  return url.startsWith(WIKI) || url.startsWith(MISSING) ? url : safeUrl(url)
}

/** The address's rest decoded, or null when it holds a percent escape that is no UTF-8
 *  (anyone can type `[x](wiki:%FF)`; review G4-3: it must never break the page). */
function decoded(rest: string): string | null {
  try {
    return decodeURIComponent(rest)
  } catch {
    return null
  }
}

function plainText(children: ReactNode): string {
  if (typeof children === 'string') return children
  if (Array.isArray(children)) return children.map(plainText).join('')
  if (children && typeof children === 'object' && 'props' in children) {
    return plainText((children as { props: { children?: ReactNode } }).props.children)
  }
  return ''
}

function heading(level: 1 | 2 | 3, withId: boolean) {
  const Tag = `h${level}` as const
  return function Heading({
    children,
    node: _node,
    ...rest
  }: ComponentPropsWithoutRef<typeof Tag> & { node?: unknown }) {
    return (
      <Tag id={withId ? headingId(plainText(children)) : undefined} {...rest}>
        {children}
      </Tag>
    )
  }
}

function MissingLink({
  title,
  children,
  onCreate,
}: {
  title: string
  children: ReactNode
  onCreate?: (title: string) => void
}) {
  const { t } = useTranslation()
  return (
    <span className="wiki-missing" title={t('wiki.links.missing')}>
      {children}
      {onCreate && (
        <button
          type="button"
          className="ml-1 rounded-sm text-xs underline underline-offset-2"
          aria-label={t('wiki.links.createNamed', { title })}
          onClick={() => onCreate(title)}
        >
          {t('wiki.links.create')}
        </button>
      )}
    </span>
  )
}

interface Props {
  /** The space `[[wiki links]]` are resolved in. */
  spaceId: string
  markdown: string
  /** Lower-case page title → page path. */
  lookup?: Map<string, string>
  /** Offered on a link to a page that does not exist (only to people who may create). */
  onCreateMissing?: (title: string) => void
  /** Show an image from another host as its words alone, without the link to it (a
   *  converted file's preview, plan M5 rest Review Focus 5); none is ever fetched. */
  localImagesOnly?: boolean
  /** Headings carry ids for anchors (default). Off in a dialog over a page (a file's
   *  preview), so its ids never repeat the page's and no anchor moves the page behind
   *  it (RA6-9). */
  headingIds?: boolean
}

export function MarkdownContent({
  spaceId,
  markdown,
  lookup,
  onCreateMissing,
  localImagesOnly = false,
  headingIds = true,
}: Props) {
  const source = lookup ? resolveWikiLinks(markdown, lookup) : markdown
  const components: Components = {
    h1: heading(1, headingIds),
    h2: heading(2, headingIds),
    h3: heading(3, headingIds),
    a: ({ href, children }) => {
      if (!href) return <span>{children}</span>
      if (href.startsWith(WIKI)) {
        const path = decoded(href.slice(WIKI.length))
        // A malformed address leads nowhere: shown like a link to a missing page.
        if (path === null) return <MissingLink title={href}>{children}</MissingLink>
        return (
          <Link to="/spaces/$spaceId/p/$" params={{ spaceId, _splat: path }}>
            <InLink.Provider value>{children}</InLink.Provider>
          </Link>
        )
      }
      if (href.startsWith(MISSING)) {
        const title = decoded(href.slice(MISSING.length))
        if (title === null) return <MissingLink title={href}>{children}</MissingLink>
        return (
          <MissingLink title={title} onCreate={onCreateMissing}>
            {children}
          </MissingLink>
        )
      }
      const external = /^(https?:|mailto:)/i.test(href)
      return (
        <a href={href} {...(external ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
          <InLink.Provider value>{children}</InLink.Provider>
        </a>
      )
    },
    img: ({ src, alt }) => {
      if (typeof src !== 'string' || !src) return null
      return <PageImage src={src} alt={alt ?? ''} linked={!localImagesOnly} />
    },
    span: ({ children, node }) => {
      const kind = node?.properties.dataFormula
      if (!kind) return <span>{children}</span>
      return <Formula latex={plainText(children)} block={kind === 'block'} />
    },
    pre: ScrollablePre,
    table: ScrollableTable,
  }
  return (
    <div className="wiki-prose">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkFormulas]}
        urlTransform={urlTransform}
        components={components}
      >
        {source}
      </ReactMarkdown>
    </div>
  )
}

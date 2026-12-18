// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/wiki/MarkdownContent.tsx
import { Link } from '@tanstack/react-router'
import type { ComponentPropsWithoutRef, ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { headingId, resolveWikiLinks, safeUrl } from './markdown'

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

function heading(level: 1 | 2 | 3) {
  const Tag = `h${level}` as const
  return function Heading({
    children,
    node: _node,
    ...rest
  }: ComponentPropsWithoutRef<typeof Tag> & { node?: unknown }) {
    return (
      <Tag id={headingId(plainText(children))} {...rest}>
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
  /** Load only images of this app (a converted file's preview, plan M5 rest Review
   *  Focus 5): an image from another host shows as its words, never fetched. */
  localImagesOnly?: boolean
}

/** A relative address (no scheme, not `//host`): served by this app. Read as the
 *  browser's URL parser reads it: leading controls and spaces, tabs and line breaks
 *  dropped, `\\` as `/`. */
function isLocal(src: string): boolean {
  let start = 0
  while (start < src.length && src.charCodeAt(start) <= 0x20) start++
  const url = src.slice(start).replace(/[\t\n\r]/g, '')
  return !/^[a-z][a-z0-9+.-]*:/i.test(url) && !/^[/\\]{2}/.test(url)
}

export function MarkdownContent({
  spaceId,
  markdown,
  lookup,
  onCreateMissing,
  localImagesOnly = false,
}: Props) {
  const { t } = useTranslation()
  const source = lookup ? resolveWikiLinks(markdown, lookup) : markdown
  const components: Components = {
    h1: heading(1),
    h2: heading(2),
    h3: heading(3),
    a: ({ href, children }) => {
      if (!href) return <span>{children}</span>
      if (href.startsWith(WIKI)) {
        const path = decoded(href.slice(WIKI.length))
        // A malformed address leads nowhere: shown like a link to a missing page.
        if (path === null) return <MissingLink title={href}>{children}</MissingLink>
        return (
          <Link to="/spaces/$spaceId/p/$" params={{ spaceId, _splat: path }}>
            {children}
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
          {children}
        </a>
      )
    },
    img: ({ src, alt }) => {
      if (typeof src !== 'string' || !src) return null
      if (localImagesOnly && !isLocal(src))
        return (
          <span className="wiki-outside-image">
            {t('wiki.links.outsideImage', { alt: alt ?? '' })}
          </span>
        )
      return <img src={src} alt={alt ?? ''} />
    },
  }
  return (
    <div className="wiki-prose">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        urlTransform={urlTransform}
        components={components}
      >
        {source}
      </ReactMarkdown>
    </div>
  )
}

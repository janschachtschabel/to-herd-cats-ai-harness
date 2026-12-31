// Ported-from: to-herd-cats-ai@46352bb:frontend/src/features/wiki/MarkdownContent.tsx
import { Link } from '@tanstack/react-router'
import { createContext, useContext, useMemo, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ScrollablePre, ScrollableTable } from '@/features/shared/scrollable'
import { Formula } from './formula/Formula'
import { remarkFormulas } from './formula/remarkFormulas'
import { InLink } from './inLink'
import { remarkHeadingIds } from './headings'
import { resolveWikiLinks, safeUrl } from './markdown'
import { remarkObsidian } from './obsidian/remarkObsidian'
import { PageImage } from './PageImage'

const WIKI = 'wiki:'
const MISSING = 'wiki-missing:'
/** A page by its id, maybe at a heading: how an import and the editor's link list link one. */
const BY_ID = /^\/go\/page\/([\w-]+)(?:#(.+))?$/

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

/** Makes the page a link names; none for people who may not. */
const CreateMissing = createContext<((title: string) => void) | undefined>(undefined)

function MissingLink({
  title,
  creatable = false,
  children,
}: {
  title: string
  creatable?: boolean
  children: ReactNode
}) {
  const { t } = useTranslation()
  const create = useContext(CreateMissing)
  const onCreate = creatable ? create : undefined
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

function pageComponents(spaceId: string, localImagesOnly: boolean): Components {
  return {
    a: ({ href, title, children }) => {
      const embed = title === 'embed' ? 'wiki-embed' : undefined
      if (!href) return <span>{children}</span>
      if (href.startsWith(WIKI)) {
        const [page = '', part] = href.slice(WIKI.length).split('#')
        const path = decoded(page)
        const hash = part === undefined ? undefined : (decoded(part) ?? undefined)
        // A malformed address leads nowhere: shown like a link to a missing page.
        if (path === null) return <MissingLink title={href}>{children}</MissingLink>
        return (
          <Link
            to="/spaces/$spaceId/p/$"
            params={{ spaceId, _splat: path }}
            hash={hash}
            className={embed}
          >
            <InLink.Provider value>{children}</InLink.Provider>
          </Link>
        )
      }
      if (href.startsWith(MISSING)) {
        const title = decoded(href.slice(MISSING.length))
        if (title === null) return <MissingLink title={href}>{children}</MissingLink>
        return (
          <MissingLink title={title} creatable>
            {children}
          </MissingLink>
        )
      }
      const [, pageId, part] = BY_ID.exec(href) ?? []
      if (pageId) {
        const hash = part === undefined ? undefined : (decoded(part) ?? undefined)
        return (
          <Link
            to="/go/page/$pageId"
            params={{ pageId }}
            search={{ file: true }}
            hash={hash}
            preload={false}
            className={embed}
          >
            <InLink.Provider value>{children}</InLink.Provider>
          </Link>
        )
      }
      const external = /^(https?:|mailto:)/i.test(href)
      return (
        <a
          href={href}
          className={embed}
          {...(external ? { target: '_blank', rel: 'noopener noreferrer' } : {})}
        >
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
}

interface Props {
  /** The space `[[wiki links]]` are resolved in. */
  spaceId: string
  markdown: string
  /** Every name of a page → its path (`obsidian/names.pageNames`). */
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
  // The same components at each drawing: a new one would make every element anew, and each
  // key typed beside the preview would draw all its formulas again.
  const components = useMemo(
    () => pageComponents(spaceId, localImagesOnly),
    [spaceId, localImagesOnly],
  )
  return (
    <div className="wiki-prose">
      <CreateMissing.Provider value={onCreateMissing}>
        <ReactMarkdown
          remarkPlugins={[
            remarkGfm,
            remarkFormulas,
            [remarkObsidian, { names: lookup }],
            ...(headingIds ? [remarkHeadingIds] : []),
          ]}
          urlTransform={urlTransform}
          components={components}
        >
          {source}
        </ReactMarkdown>
      </CreateMissing.Provider>
    </div>
  )
}

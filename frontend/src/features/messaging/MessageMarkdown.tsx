import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ScrollablePre, ScrollableTable } from '@/features/shared/scrollable'
import { safeUrl } from '@/features/wiki/markdown'
import { asChips } from './mentions'

const MENTION = 'user:'
const AGENT = 'agent:'

/** A mention keeps its `user:` or `agent:` target (rendered as a name, never as a
 *  link); every other target passes the wiki's check (http, https, mailto, relative). */
function urlTransform(url: string): string {
  return url.startsWith(MENTION) || url.startsWith(AGENT) ? url : safeUrl(url)
}

function isLocal(src: string): boolean {
  return src.startsWith('/') && !src.startsWith('//')
}

/** A message's Markdown, with the wiki's safe renderer: GFM, never raw HTML (no
 *  rehype-raw), links only to allowed targets. `@[Name](user:<id>)` shows as a
 *  highlighted name, more so when it names `meId`. */
export function MessageMarkdown({ markdown, meId }: { markdown: string; meId?: string }) {
  const components: Components = {
    a: ({ href, children }) => {
      if (!href) return <span>{children}</span>
      if (href.startsWith(AGENT)) return <span className="mention">{children}</span>
      if (href.startsWith(MENTION)) {
        const mine = href.slice(MENTION.length).toLowerCase() === meId?.toLowerCase()
        return <span className={mine ? 'mention mention-me' : 'mention'}>{children}</span>
      }
      const external = /^(https?:|mailto:)/i.test(href)
      return (
        <a href={href} {...(external ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
          {children}
        </a>
      )
    },
    // Only images of this installation (a path); one from elsewhere would be a
    // request to a third party, so only its text shows.
    img: ({ src, alt }) =>
      typeof src === 'string' && isLocal(src) ? (
        <img src={src} alt={alt ?? ''} loading="lazy" />
      ) : (
        <span>{alt}</span>
      ),
    pre: ScrollablePre,
    table: ScrollableTable,
  }
  const source = asChips(markdown)
  return (
    <div className="wiki-prose message-prose">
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

import { Link } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import type { WikiPage } from '@/lib/api'
import { readPageLink } from '../obsidian/links'
import { useWiki } from '../WikiContext'

/** The page's further properties (YAML an Obsidian note carries): name and values, links
 *  among them pressed; text that is no list of properties is shown as written. */
export function PropertyList({ page }: { page: WikiPage }) {
  const { t } = useTranslation()
  if (!page.properties.trim()) return null
  return (
    <div
      role="group"
      aria-label={t('wiki.properties.title')}
      className="mb-5 max-w-3xl rounded-lg border px-4 py-2 text-sm"
    >
      {page.property_list ? (
        <dl className="grid gap-x-6 gap-y-1 sm:grid-cols-[minmax(6rem,12rem)_minmax(0,1fr)]">
          {page.property_list.map(({ name, values }, at) => (
            <div key={at} className="contents">
              <dt className="break-words text-muted-foreground">{name}</dt>
              <dd className="flex min-w-0 flex-wrap gap-x-3 [overflow-wrap:anywhere]">
                {values.length === 0 && (
                  <span className="text-muted-foreground">{t('wiki.properties.none')}</span>
                )}
                {values.map((value, i) => (
                  <Value key={i} value={value} />
                ))}
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <pre className="font-mono text-xs [overflow-wrap:anywhere] whitespace-pre-wrap">
          {page.properties}
        </pre>
      )}
    </div>
  )
}

const LINK = 'text-primary underline underline-offset-2'

function Value({ value }: { value: string }) {
  const { space, titles } = useWiki()
  const inner = /^\[\[([^[\]]+)\]\]$/.exec(value.trim())?.[1]
  if (inner) {
    const { words, href } = readPageLink(inner, titles)
    const path = /^wiki:([^#]*)(?:#(.*))?$/.exec(href)
    if (!path) return <span>{words}</span>
    return (
      <Link
        to="/spaces/$spaceId/p/$"
        params={{ spaceId: space.id, _splat: decodeURIComponent(path[1]!) }}
        hash={path[2] ? decodeURIComponent(path[2]) : undefined}
        className={LINK}
      >
        {words}
      </Link>
    )
  }
  if (/^https?:\/\/\S+$/i.test(value))
    return (
      <a href={value} target="_blank" rel="noopener noreferrer" className={LINK}>
        {value}
      </a>
    )
  return <span className="whitespace-pre-wrap">{value}</span>
}

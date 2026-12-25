import { Link } from '@tanstack/react-router'
import { FilePlus, Files } from 'lucide-react'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/features/shared/states'
import { isOwnPersonal } from '@/features/spaces/display'
import { useTree } from './queries'
import { buildTree } from './tree'
import { useWiki } from './WikiContext'

/** The space's start: its top-level pages, or how to begin. In one's own space it says
 *  first what it is for and who sees it. */
export function WikiHome() {
  const { t } = useTranslation()
  const { space, me, nodes, abilities, createPage } = useWiki()
  const own = isOwnPersonal(space, me?.user.id)
  const unread = useTree(space.id).data === undefined
  const top = useMemo(() => buildTree(nodes), [nodes])
  const intro = own && (
    <p className="mb-4 max-w-prose text-sm text-muted-foreground">{t('wiki.own.intro')}</p>
  )
  // Not read yet, or not readable (the tree beside says so): never „nothing here“.
  if (unread) return intro || null
  if (own && top.length === 0) {
    return (
      <>
        {intro}
        <EmptyState text={t('wiki.own.empty')}>
          <div className="flex flex-wrap justify-center gap-2">
            <Button onClick={() => createPage()}>
              <FilePlus aria-hidden />
              {t('wiki.home.createFirst')}
            </Button>
            <Button variant="outline" asChild>
              <Link to="/spaces/$spaceId/files" params={{ spaceId: space.id }}>
                <Files aria-hidden />
                {t('wiki.files.drop')}
              </Link>
            </Button>
          </div>
        </EmptyState>
      </>
    )
  }
  if (top.length === 0) {
    return (
      <EmptyState text={abilities.create ? t('wiki.home.emptyCreate') : t('wiki.home.empty')}>
        {abilities.create && (
          <Button onClick={() => createPage()}>
            <FilePlus aria-hidden />
            {t('wiki.home.createFirst')}
          </Button>
        )}
      </EmptyState>
    )
  }
  return (
    <section aria-labelledby="wiki-home-heading">
      {intro}
      <h2 id="wiki-home-heading" className="mb-3 text-base font-semibold">
        {t('wiki.home.title')}
      </h2>
      <ul className="card-grid gap-3">
        {top.map((node) => (
          <li key={node.id}>
            <Link
              to="/spaces/$spaceId/p/$"
              params={{ spaceId: space.id, _splat: node.path }}
              className="block rounded-lg border p-4 hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              <span className="font-medium">{node.title}</span>
              <span className="mt-1 block text-xs text-muted-foreground">
                {node.status === 'draft'
                  ? t('wiki.page.draft')
                  : t('wiki.home.children', { count: node.children.length })}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}

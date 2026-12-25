import { Link, useRouterState } from '@tanstack/react-router'
import { Search } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { useOpenSearch } from '@/features/search/SearchContext'
import { MemoryContext, useSidebarMemory } from './groups/useMemory'
import { visibleSections, type SectionId } from './nav'
import { navLinkClass } from './navStyles'
import { AdminEntry, AdminNav, type Place } from './SidebarAdmin'
import { AgentsSection } from './SidebarAgents'
import { ActivitySection, ChannelsSection, DirectSection } from './SidebarMessaging'
import { SpacesSection } from './SidebarSpaces'
import { WorkSection } from './SidebarWork'

function SearchSection() {
  const { t } = useTranslation()
  const openSearch = useOpenSearch()
  return (
    <div className="pt-3">
      <button type="button" className={navLinkClass + ' w-full'} onClick={openSearch}>
        <Search className="size-4 shrink-0" aria-hidden />
        <span className="flex-1 text-left">{t('nav.search')}</span>
        <kbd className="rounded border border-sidebar-border px-1 text-xs text-sidebar-muted-foreground">
          {t('search.shortcut')}
        </kbd>
      </button>
    </div>
  )
}

const SECTIONS: Record<Exclude<SectionId, 'admin'>, () => ReactNode> = {
  search: SearchSection,
  activity: ActivitySection,
  work: WorkSection,
  spaces: SpacesSection,
  channels: ChannelsSection,
  direct: DirectSection,
  agents: AgentsSection,
}

const START: Place = { pathname: '/spaces', search: {} }

/** Whether the page belongs to the administration, and the last one that did not. */
function useAdminArea(): { within: boolean; back: Place } {
  const location = useRouterState({ select: (state) => state.location })
  const within = location.pathname === '/admin' || location.pathname.startsWith('/admin/')
  const [back, setBack] = useState(START)
  const [seen, setSeen] = useState<string | null>(null)
  if (!within && location.href !== seen) {
    setSeen(location.href)
    setBack({ pathname: location.pathname, search: location.search })
  }
  return { within, back }
}

function Sections({ personId }: { personId: string }) {
  const { t } = useTranslation()
  const memory = useSidebarMemory(personId)
  const sections = visibleSections(useMe())
  const { within, back } = useAdminArea()
  const admin = sections.some((section) => section.id === 'admin')
  return (
    <MemoryContext value={memory}>
      <nav aria-label={t('nav.label')} className="flex min-h-0 flex-1 flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-4">
          {within && admin ? (
            <section data-section="admin">
              <AdminNav back={back} />
            </section>
          ) : (
            sections.map(({ id }) => {
              if (id === 'admin') return null
              const Render = SECTIONS[id]
              return (
                <section key={id} data-section={id}>
                  <Render />
                </section>
              )
            })
          )}
        </div>
        {admin && !within && (
          <section
            data-section="admin"
            className="shrink-0 border-t border-sidebar-border px-2 py-2"
          >
            <AdminEntry />
          </section>
        )}
      </nav>
    </MemoryContext>
  )
}

export function Sidebar() {
  const { t } = useTranslation()
  const personId = useMe()?.user.id ?? ''
  return (
    <div className="flex h-full flex-col">
      <Link
        to="/spaces"
        className="flex h-12 shrink-0 items-center gap-2 border-b border-sidebar-border px-4"
      >
        <span aria-hidden className="inline-block size-2.5 rounded-full bg-sidebar-primary" />
        <span className="text-sm font-semibold tracking-tight">{t('app.name')}</span>
      </Link>
      <Sections key={personId} personId={personId} />
    </div>
  )
}

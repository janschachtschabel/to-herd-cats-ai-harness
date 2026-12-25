import { Link, useMatches } from '@tanstack/react-router'
import { useTranslation } from 'react-i18next'
import { TabRow, tabLook } from '@/features/shared/TabRow'

/** The pages of the AI administration in three groups, by what one comes for. */
const GROUPS = [
  {
    labelKey: 'ai.tabs.models',
    pages: [
      { to: '/admin/ai', labelKey: 'ai.tabs.connections' },
      { to: '/admin/ai/assignments', labelKey: 'ai.tabs.assignments' },
      { to: '/admin/ai/index', labelKey: 'ai.tabs.index' },
    ],
  },
  {
    labelKey: 'ai.tabs.limits',
    pages: [
      { to: '/admin/ai/usage', labelKey: 'ai.tabs.usage' },
      { to: '/admin/ai/budgets', labelKey: 'ai.tabs.budgets' },
    ],
  },
  {
    labelKey: 'ai.tabs.tools',
    pages: [
      { to: '/admin/ai/mcp', labelKey: 'ai.tabs.mcp' },
      { to: '/admin/ai/mcp-servers', labelKey: 'ai.tabs.mcpServers' },
      { to: '/admin/ai/connectors', labelKey: 'ai.tabs.connectors' },
      { to: '/admin/ai/catalog', labelKey: 'ai.tabs.catalog' },
    ],
  },
] as const

/** A page counts on the pages below it too (one server's page), the first one, whose
 *  address begins every other, alone. */
function shows(path: string, to: string): boolean {
  return path === to || (to !== '/admin/ai' && path.startsWith(`${to}/`))
}

/** The AI administration's groups as links, and below them the pages of the open one. */
export function AiAdminTabs() {
  const { t } = useTranslation()
  // The page shown, not the address: that changes while the next page still loads, and
  // its tabs would stand on the page being left, to be swapped away under a click.
  const path = useMatches({
    select: (matches) => (matches.at(-1)?.pathname ?? '').replace(/\/$/, ''),
  })
  const open = GROUPS.find((group) => group.pages.some((page) => shows(path, page.to)))
  return (
    <div className="mb-6 flex flex-col gap-2">
      <TabRow label={t('ai.tabs.label')}>
        {GROUPS.map((group) => (
          <Link
            key={group.labelKey}
            to={group.pages[0].to}
            {...tabLook(group === open ? 'group' : 'none')}
          >
            {t(group.labelKey)}
          </Link>
        ))}
      </TabRow>
      {open && (
        <TabRow label={t(open.labelKey)} nested>
          {open.pages.map((page) => (
            <Link
              key={page.to}
              to={page.to}
              {...tabLook(shows(path, page.to) ? 'page' : 'none', true)}
            >
              {t(page.labelKey)}
            </Link>
          ))}
        </TabRow>
      )}
    </div>
  )
}

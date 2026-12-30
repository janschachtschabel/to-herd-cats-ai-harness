import type { Me, Permission } from '@/lib/api'

/** The milestone this build is at; sections of later milestones stay hidden. */
export const CURRENT_MILESTONE = 6

export type SectionId =
  'activity' | 'search' | 'channels' | 'direct' | 'spaces' | 'work' | 'agents' | 'admin'

export interface NavSection {
  id: SectionId
  /** The milestone that brings the section (spec section 14). */
  milestone: number
  /** Shown only to people holding at least one of these rights. */
  anyOf?: Permission[]
}

/** The sidebar, top to bottom (design 2026-12-25-seitenleiste): the search and what is
 *  new, the daily work, then the places and conversations, and working with agents; the
 *  administration at the foot. */
export const NAV_SECTIONS: readonly NavSection[] = [
  { id: 'search', milestone: 2 },
  { id: 'activity', milestone: 3 },
  { id: 'work', milestone: 4 },
  { id: 'spaces', milestone: 1 },
  { id: 'channels', milestone: 3 },
  { id: 'direct', milestone: 3 },
  // Working with agents (plan M6): releases, runs, one's own agents.
  { id: 'agents', milestone: 6, anyOf: ['ai.use', 'agent.manage'] },
  {
    id: 'admin',
    milestone: 1,
    anyOf: [
      'user.manage',
      'group.manage',
      'tag.manage',
      'audit.read',
      'dm.inspect',
      'ai.manage',
      'agent.manage',
      'skill.manage',
      'calendar.manage',
      'board.manage',
      'drive.manage',
      'mail.manage',
      'backup.manage',
    ],
  },
]

/** The themes the administration's pages stand under, in this order. */
export const ADMIN_THEMES = ['people', 'ai', 'services', 'control', 'operation'] as const
export type AdminTheme = (typeof ADMIN_THEMES)[number]

export interface AdminLink {
  theme: AdminTheme
  to:
    | '/admin/users'
    | '/admin/sign-in'
    | '/admin/groups'
    | '/admin/tags'
    | '/admin/audit'
    | '/admin/dm-inspect'
    | '/admin/ai'
    | '/admin/assistant'
    | '/admin/agents'
    | '/admin/skills'
    | '/admin/calendar'
    | '/admin/whiteboards'
    | '/admin/integrations'
    | '/admin/backup'
    | '/admin/system'
  labelKey:
    | 'nav.users'
    | 'nav.signIn'
    | 'nav.groups'
    | 'nav.tags'
    | 'nav.audit'
    | 'nav.dmInspect'
    | 'nav.ai'
    | 'nav.assistant'
    | 'nav.agents'
    | 'nav.skills'
    | 'nav.calendarSettings'
    | 'nav.boards'
    | 'nav.integrations'
    | 'nav.backup'
    | 'nav.system'
  permission: Permission
}

export const ADMIN_LINKS: readonly AdminLink[] = [
  { theme: 'people', to: '/admin/users', labelKey: 'nav.users', permission: 'user.manage' },
  { theme: 'people', to: '/admin/sign-in', labelKey: 'nav.signIn', permission: 'user.manage' },
  { theme: 'people', to: '/admin/groups', labelKey: 'nav.groups', permission: 'group.manage' },
  { theme: 'control', to: '/admin/tags', labelKey: 'nav.tags', permission: 'tag.manage' },
  { theme: 'control', to: '/admin/audit', labelKey: 'nav.audit', permission: 'audit.read' },
  {
    theme: 'control',
    to: '/admin/dm-inspect',
    labelKey: 'nav.dmInspect',
    permission: 'dm.inspect',
  },
  {
    theme: 'control',
    to: '/admin/whiteboards',
    labelKey: 'nav.boards',
    permission: 'board.manage',
  },
  { theme: 'ai', to: '/admin/ai', labelKey: 'nav.ai', permission: 'ai.manage' },
  {
    theme: 'ai',
    to: '/admin/assistant',
    labelKey: 'nav.assistant',
    permission: 'agent.manage',
  },
  { theme: 'ai', to: '/admin/agents', labelKey: 'nav.agents', permission: 'agent.manage' },
  { theme: 'ai', to: '/admin/skills', labelKey: 'nav.skills', permission: 'skill.manage' },
  {
    theme: 'services',
    to: '/admin/calendar',
    labelKey: 'nav.calendarSettings',
    permission: 'calendar.manage',
  },
  {
    theme: 'services',
    to: '/admin/integrations',
    labelKey: 'nav.integrations',
    permission: 'drive.manage',
  },
  {
    theme: 'services',
    to: '/admin/integrations',
    labelKey: 'nav.integrations',
    permission: 'mail.manage',
  },
  // Owners only (plan M9 decision 10): an archive holds every direct message.
  { theme: 'operation', to: '/admin/backup', labelKey: 'nav.backup', permission: 'backup.manage' },
  // What the operator configured (plan Schlusspaket Task 8): owners and admins.
  { theme: 'operation', to: '/admin/system', labelKey: 'nav.system', permission: 'audit.read' },
]

function holds(me: Me | null, permission: Permission): boolean {
  return me?.permissions.includes(permission) ?? false
}

/** The sections `me` sees at `milestone`. */
export function visibleSections(
  me: Me | null,
  milestone: number = CURRENT_MILESTONE,
): NavSection[] {
  return NAV_SECTIONS.filter(
    (section) =>
      section.milestone <= milestone &&
      (!section.anyOf || section.anyOf.some((permission) => holds(me, permission))),
  )
}

/** The administration pages `me` may open. */
export function adminLinks(me: Me | null): AdminLink[] {
  // A page that either of two rights opens is listed once per right: shown once.
  const held = ADMIN_LINKS.filter((link) => holds(me, link.permission))
  return held.filter((link, i) => held.findIndex((other) => other.to === link.to) === i)
}

/** The administration pages `me` may open, by theme; a theme without any is left out. */
export function adminThemes(me: Me | null): { theme: AdminTheme; links: AdminLink[] }[] {
  const links = adminLinks(me)
  return ADMIN_THEMES.map((theme) => ({
    theme,
    links: links.filter((link) => link.theme === theme),
  })).filter((group) => group.links.length > 0)
}

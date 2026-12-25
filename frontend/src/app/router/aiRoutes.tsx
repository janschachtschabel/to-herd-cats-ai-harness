import { createRoute, lazyRouteComponent, notFound } from '@tanstack/react-router'
import { STOP_REASONS_ALL } from '@/features/agents/display'
import { hasPermission } from '@/features/auth/queries'
import type { RunFilters } from '@/features/runs/queries'
import type { Me } from '@/lib/api'
import { appRoute } from './base'
import { messageSearch, oauthDoneSearch } from './search'

// Working with agents (plan M6 task 12): runs, the run page, an agent's runs, my
// releases. Every
// view is its own chunk, as in routes.tsx.
const ChatPage = lazyRouteComponent(() => import('@/features/assistant/ChatPage'), 'ChatPage')
const MyRunsPage = lazyRouteComponent(() => import('@/features/runs/RunsPages'), 'MyRunsPage')
const AgentRunsPage = lazyRouteComponent(() => import('@/features/runs/RunsPages'), 'AgentRunsPage')
const RunScreen = lazyRouteComponent(() => import('@/features/runs/RunScreen'), 'RunScreen')
const MyAgentsPage = lazyRouteComponent(
  () => import('@/features/agents/personal/MyAgentsPage'),
  'MyAgentsPage',
)
const PersonalAgentPage = lazyRouteComponent(
  () => import('@/features/agents/personal/PersonalAgentPage'),
  'PersonalAgentPage',
)
const MyAutomationsPage = lazyRouteComponent(
  () => import('@/features/automations/AutomationsPages'),
  'MyAutomationsPage',
)
const AutomationScreen = lazyRouteComponent(
  () => import('@/features/automations/AutomationScreen'),
  'AutomationScreen',
)
const ApprovalsPage = lazyRouteComponent(
  () => import('@/features/approvals/ApprovalsPage'),
  'ApprovalsPage',
)

const MyConnectionsPage = lazyRouteComponent(
  () => import('@/features/mcp/my/MyConnectionsPage'),
  'MyConnectionsPage',
)
const OAuthDonePage = lazyRouteComponent(
  () => import('@/features/mcp/OAuthDonePage'),
  'OAuthDonePage',
)

const RUN_STATES = new Set(['queued', 'running', 'waiting', 'done'])
const STOP_REASONS = new Set<string>(STOP_REASONS_ALL)

/** A run list's filters from the address; anything unknown is undefined (every key is
 *  returned: the router lays the result over the raw search). */
export function runSearch(search: Record<string, unknown>): RunFilters {
  const state = typeof search.state === 'string' && RUN_STATES.has(search.state)
  const reason = typeof search.stop_reason === 'string' && STOP_REASONS.has(search.stop_reason)
  return {
    state: state ? (search.state as RunFilters['state']) : undefined,
    stop_reason: reason ? (search.stop_reason as RunFilters['stop_reason']) : undefined,
  }
}

/** "My runs" are for people with AI or who manage agents (the API answers 404 else). */
function requireRuns(me: Me): void {
  if (!hasPermission(me, 'ai.use') && !hasPermission(me, 'agent.manage')) throw notFound()
}

const myRunsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/runs',
  validateSearch: runSearch,
  loader: ({ context }) => {
    requireRuns(context.me)
    return MyRunsPage.preload?.()
  },
  component: function MyRunsRoute() {
    const filters = myRunsRoute.useSearch()
    const navigate = myRunsRoute.useNavigate()
    return (
      <MyRunsPage
        filters={filters}
        onFilters={(next) => void navigate({ search: next, replace: true })}
      />
    )
  },
})

/** One run; whoever the API does not show it to gets its 404 in words. */
const runRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/runs/$runId',
  loader: () => RunScreen.preload?.(),
  component: function RunRoute() {
    const { runId } = runRoute.useParams()
    return <RunScreen runId={runId} />
  },
})

/** Every run of an agent (its responsible person, its owner, agent admins). */
const agentRunsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/agents/$agentId/runs',
  validateSearch: runSearch,
  loader: () => AgentRunsPage.preload?.(),
  component: function AgentRunsRoute() {
    const { agentId } = agentRunsRoute.useParams()
    const filters = agentRunsRoute.useSearch()
    const navigate = agentRunsRoute.useNavigate()
    return (
      <AgentRunsPage
        agentId={agentId}
        filters={filters}
        onFilters={(next) => void navigate({ search: next, replace: true })}
      />
    )
  },
})

/** The releases agents asked of me (people with AI; others are never asked). */
const approvalsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/approvals',
  loader: ({ context }) => {
    requireRuns(context.me)
    return ApprovalsPage.preload?.()
  },
  component: ApprovalsPage,
})

/** One's personal agents: for people with AI (whether new ones may be made, the page
 *  says from `agent.create_personal`). */
function requireAi(me: Me): void {
  if (!hasPermission(me, 'ai.use')) throw notFound()
}

const myAgentsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/my-agents',
  loader: ({ context }) => {
    requireAi(context.me)
    return MyAgentsPage.preload?.()
  },
  component: MyAgentsPage,
})

/** One of my agents (anyone else's answers 404 from the API, in words). */
const personalAgentRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/my-agents/$agentId',
  loader: ({ context }) => {
    requireAi(context.me)
    return PersonalAgentPage.preload?.()
  },
  component: function PersonalAgentRoute() {
    const { agentId } = personalAgentRoute.useParams()
    return <PersonalAgentPage agentId={agentId} />
  },
})

/** My automations (plan M7): for people with AI or who manage agents (the API answers
 *  404 to everyone else). */
const myAutomationsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/automations',
  loader: ({ context }) => {
    requireRuns(context.me)
    return MyAutomationsPage.preload?.()
  },
  component: MyAutomationsPage,
})

/** One automation; whoever the API does not show it to gets its 404 in words. */
const automationRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/automations/$automationId',
  loader: () => AutomationScreen.preload?.(),
  component: function AutomationRoute() {
    const { automationId } = automationRoute.useParams()
    return <AutomationScreen automationId={automationId} />
  },
})

/** My connections to external servers that act in my name (plan M8): people with AI. */
const myConnectionsRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/my-connections',
  loader: ({ context }) => {
    requireAi(context.me)
    return MyConnectionsPage.preload?.()
  },
  component: MyConnectionsPage,
})

/** Where a provider's sign-in comes back to (the API's callback redirects here with a
 *  fixed status word); anyone signed in may land here, the links say where to go on. */
const oauthDoneRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/ai/oauth/done',
  validateSearch: oauthDoneSearch,
  loader: () => OAuthDonePage.preload?.(),
  component: function OAuthDoneRoute() {
    const { status } = oauthDoneRoute.useSearch()
    return <OAuthDonePage status={status} />
  },
})

/** The chat's page: for people with AI, and for whoever may switch the chat on. */
function requireAiOrManager(me: Me): void {
  if (!hasPermission(me, 'ai.use') && !hasPermission(me, 'agent.manage')) throw notFound()
}

/** The AI chat: my chats and how to begin; one chat, a message's thread beside it. */
const chatRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/chat',
  loader: async ({ context }) => {
    requireAiOrManager(context.me)
    await ChatPage.preload?.()
  },
  component: function ChatRoute() {
    return <ChatPage />
  },
})
const openChatRoute = createRoute({
  getParentRoute: () => appRoute,
  path: '/chat/$chatId',
  validateSearch: messageSearch,
  loader: async ({ context }) => {
    requireAiOrManager(context.me)
    await ChatPage.preload?.()
  },
  component: function OpenChatRoute() {
    const { chatId } = openChatRoute.useParams()
    const { thread, message } = openChatRoute.useSearch()
    return <ChatPage chatId={chatId} thread={thread} message={message} />
  },
})

export const aiWorkRoutes = [
  chatRoute,
  openChatRoute,
  myConnectionsRoute,
  oauthDoneRoute,
  myRunsRoute,
  runRoute,
  agentRunsRoute,
  approvalsRoute,
  myAgentsRoute,
  personalAgentRoute,
  myAutomationsRoute,
  automationRoute,
]

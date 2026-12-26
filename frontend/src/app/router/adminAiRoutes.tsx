import { createRoute, lazyRouteComponent } from '@tanstack/react-router'
import { adminRoute, requirePermission } from './adminBase'
import { serverSearch, skillsSearch } from './search'

const ConnectionsPage = lazyRouteComponent(
  () => import('@/features/ai/connections/ConnectionsPage'),
  'ConnectionsPage',
)
const AssignmentsPage = lazyRouteComponent(
  () => import('@/features/ai/assignments/AssignmentsPage'),
  'AssignmentsPage',
)
const UsagePage = lazyRouteComponent(() => import('@/features/ai/usage/UsagePage'), 'UsagePage')
const BudgetsPage = lazyRouteComponent(
  () => import('@/features/ai/budgets/BudgetsPage'),
  'BudgetsPage',
)
const EmbeddingIndexPage = lazyRouteComponent(
  () => import('@/features/ai/index/EmbeddingIndexPage'),
  'EmbeddingIndexPage',
)
const McpAdminPage = lazyRouteComponent(
  () => import('@/features/tokens/McpAdminPage'),
  'McpAdminPage',
)
const ServersPage = lazyRouteComponent(
  () => import('@/features/mcp/servers/ServersPage'),
  'ServersPage',
)
const ServerPage = lazyRouteComponent(
  () => import('@/features/mcp/servers/ServerPage'),
  'ServerPage',
)
const ConnectorsPage = lazyRouteComponent(
  () => import('@/features/mcp/connectors/ConnectorsPage'),
  'ConnectorsPage',
)
const CatalogPage = lazyRouteComponent(
  () => import('@/features/mcp/catalog/CatalogPage'),
  'CatalogPage',
)
const AgentsPage = lazyRouteComponent(() => import('@/features/agents/AgentsPage'), 'AgentsPage')
const AgentAdminPage = lazyRouteComponent(
  () => import('@/features/agents/admin/AgentAdminPage'),
  'AgentAdminPage',
)

const AssistantPage = lazyRouteComponent(
  () => import('@/features/assistant/admin/AssistantPage'),
  'AssistantPage',
)
const SkillsAdminPage = lazyRouteComponent(
  () => import('@/features/skills/SkillsAdminPage'),
  'SkillsAdminPage',
)

const aiRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: ConnectionsPage,
})

const aiAssignmentsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/assignments',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: AssignmentsPage,
})

const aiUsageRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/usage',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: UsagePage,
})

const aiBudgetsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/budgets',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: BudgetsPage,
})

/** The semantic index (plan M5 rest task 11): the model, the generations, „Neu indexieren“. */
const aiIndexRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/index',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: EmbeddingIndexPage,
})

/** MCP access (plan M8): the switch, the data location and every access token. */
const mcpAccessRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/mcp',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: McpAdminPage,
})

/** External MCP servers (plan M8): the list, and one server with its tools. */
const mcpServersRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/mcp-servers',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: ServersPage,
})

const mcpServerRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/mcp-servers/$serverId',
  validateSearch: serverSearch,
  loader: async ({ context }) => {
    requirePermission(context.me, 'ai.manage')
    await ServerPage.preload?.()
  },
  component: function McpServerRoute() {
    const { serverId } = mcpServerRoute.useParams()
    const { read } = mcpServerRoute.useSearch()
    return <ServerPage serverId={serverId} read={read} />
  },
})

const mcpConnectorsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/connectors',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: ConnectorsPage,
})

const mcpCatalogRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/ai/catalog',
  loader: ({ context }) => requirePermission(context.me, 'ai.manage'),
  component: CatalogPage,
})

const agentsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/agents',
  loader: ({ context }) => requirePermission(context.me, 'agent.manage'),
  component: AgentsPage,
})

/** One agent: its level, tool grants, spaces and skills. */
const agentRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/agents/$agentId',
  loader: async ({ context }) => {
    requirePermission(context.me, 'agent.manage')
    await AgentAdminPage.preload?.()
  },
  component: function AgentRoute() {
    const { agentId } = agentRoute.useParams()
    return <AgentAdminPage agentId={agentId} />
  },
})

/** The AI chat for everyone (`agent.manage`): on or off, and what it may do. */
const assistantRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/assistant',
  loader: async ({ context }) => {
    requirePermission(context.me, 'agent.manage')
    await AssistantPage.preload?.()
  },
  component: AssistantPage,
})

/** Every skill of the organisation (`skill.manage`); `?view=proposals`: the
 *  proposals for skills. */
const skillsRoute = createRoute({
  getParentRoute: () => adminRoute,
  path: '/skills',
  validateSearch: skillsSearch,
  loader: async ({ context }) => {
    requirePermission(context.me, 'skill.manage')
    await SkillsAdminPage.preload?.()
  },
  component: function SkillsRoute() {
    const { view } = skillsRoute.useSearch()
    return <SkillsAdminPage view={view ?? 'skills'} />
  },
})

/** The administration of AI (`ai.manage`), MCP, agents and skills, in the order the
 *  administration lists them. */
export const adminAiRoutes = [
  aiRoute,
  aiAssignmentsRoute,
  aiUsageRoute,
  aiBudgetsRoute,
  aiIndexRoute,
  mcpAccessRoute,
  mcpServersRoute,
  mcpServerRoute,
  mcpConnectorsRoute,
  mcpCatalogRoute,
  assistantRoute,
  agentsRoute,
  agentRoute,
  skillsRoute,
] as const

import type { ReactElement } from 'react'
import { GroupDialog } from '@/features/admin/groups/GroupDialog'
import { ProviderDialog } from '@/features/admin/oidc/ProviderDialog'
import { EditUserDialog } from '@/features/admin/users/EditUserDialog'
import { useUsers } from '@/features/admin/users/queries'
import { AgentDialog } from '@/features/agents/AgentDialog'
import { ExternalAgentDialog } from '@/features/agents/external/ExternalAgentDialog'
import { PersonalAgentDialog } from '@/features/agents/personal/PersonalAgentDialog'
import { ConnectionDialog } from '@/features/ai/connections/ConnectionDialog'
import { GoogleAppEditDialog } from '@/features/calendars/admin/GoogleAppEditDialog'
import { useAdminCalendar } from '@/features/calendars/admin/appsQueries'
import { ConnectImap } from '@/features/mail/mailboxes/ConnectImap'
import { useConnectors, useOAuthClients } from '@/features/mcp/connectorQueries'
import { ClientDialog } from '@/features/mcp/connectors/ClientDialog'
import { ConnectorDialog } from '@/features/mcp/connectors/ConnectorDialog'
import { ServerDialog } from '@/features/mcp/servers/ServerDialog'
import { SkillFormDialog } from '@/features/skills/SkillFormDialog'
import { SpaceSettingsDialog } from '@/features/spaces/SpaceSettingsDialog'
import { useSystemTags } from '@/features/tags/queries'
import { TagDialog } from '@/features/tags/TagDialog'
import type { Group, Schemas } from '@/lib/api'
import { makeApp } from './calendarSync'
import { makeExternalAgent } from './external'
import { makeMailbox } from './mail'
import { makeClient, makeConnector, makeServer } from './mcp'
import { makeSkillDetail } from './skills'
import { makeSpace, makeTag, makeUser } from './api'
import { noop } from './liveRow'

export const connection: Schemas['ConnectionOut'] = {
  id: '00000000-0000-7000-8000-00000000c001',
  name: 'Stub',
  kind: 'local',
  base_url: 'http://127.0.0.1:8099/v1',
  secret: { set: true, kind: 'enc' },
  models: ['gpt-6-luna'],
  param_family: 'max_tokens',
  extra_body: {},
  supports_tools: true,
  data_location: 'local',
  max_concurrency: 4,
  requests_per_minute: 60,
  purpose: 'chat',
  enabled: true,
  prices: {},
  streaming: true,
  version: 1,
  created_at: '2026-11-13T08:00:00Z',
  updated_at: '2026-11-13T08:00:00Z',
}

export const provider: Schemas['ProviderOut'] = {
  id: '00000000-0000-7000-8000-0000000001a1',
  key: 'firma',
  name: 'Firma',
  kind: 'generic',
  issuer: 'https://login.example.com',
  client_id: 'client-123',
  client_secret: { set: true, kind: 'enc' },
  scopes: 'openid email profile',
  trust_email: false,
  allow_signup: false,
  allowed_domains: [],
  enabled: true,
  discovered: true,
  callback_url: 'https://herd.example/api/auth/oidc/firma/callback',
  version: 1,
}

const group: Group = {
  id: '00000000-0000-7000-8000-0000000002a1',
  name: 'Redaktion',
  description: null,
  version: 1,
} as Group

const agent = makeExternalAgent({
  kind: 'internal',
  connection_id: connection.id,
  model: 'gpt-6-luna',
  version: 1,
})

export interface Row {
  id: string
  version: number
}

export interface Case<R extends Row> {
  name: string
  row: R
  /** What somebody else changed meanwhile, and the field's label. */
  theirs: Partial<R>
  named: string
  form: (row: R) => ReactElement
  /** The field typed into, what it is given and the change that is sent. */
  label: string
  typed: string
  mine: Record<string, unknown>
  patch: string
  /** Where the current row is read: by itself, or in a list (`paged`). */
  read: string
  paged?: boolean
  /** The list the row is one of, as its page holds it. */
  useList?: () => unknown
}

type Given<R extends Row> = Omit<Case<R>, 'typed'> & { typed?: string }

const define = <R extends Row>(given: Given<R>) =>
  ({ typed: 'Neu', ...given }) as unknown as Case<Row>

/** Each form of a row, with what is typed here and what somebody else changed. */
export const cases = [
  define({
    name: 'AI connection',
    row: connection,
    theirs: { base_url: 'http://127.0.0.1:9000/v1' },
    named: 'Adresse (Basis-URL)',
    form: (row) => <ConnectionDialog open connection={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: `/api/ai/connections/${connection.id}`,
    read: `/api/ai/connections/${connection.id}`,
  }),
  define({
    name: 'sign-in provider',
    row: provider,
    theirs: { enabled: false },
    named: 'Eingeschaltet (Knopf auf der Anmeldeseite)',
    form: (row) => <ProviderDialog open provider={row} onOpenChange={noop} />,
    label: 'Client-ID',
    typed: 'neu-1',
    mine: { client_id: 'neu-1' },
    patch: `/api/admin/oidc-providers/${provider.id}`,
    read: `/api/admin/oidc-providers/${provider.id}`,
  }),
  define({
    name: 'MCP server',
    row: makeServer({ id: 'srv-1', connector_scope: 'none' }),
    theirs: { data_location: 'eu' },
    named: 'Datenort',
    form: (row) => <ServerDialog open server={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/ai/mcp-servers/srv-1',
    read: '/api/ai/mcp-servers/srv-1',
  }),
  define({
    name: 'connector',
    row: makeConnector({ id: 'con-1' }),
    theirs: { auth_kind: 'header', header_name: 'X-Key' },
    named: 'Art, Name der Kopfzeile',
    form: (row) => <ConnectorDialog open scope="shared" connector={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/ai/connectors/con-1',
    read: '/api/ai/connectors',
    paged: true,
    useList: () => useConnectors('shared'),
  }),
  define({
    name: 'OAuth app',
    row: makeClient({ id: 'cl-1' }),
    theirs: { token_endpoint: 'https://git.example/token' },
    named: 'Token-Adresse (token endpoint)',
    form: (row) => <ClientDialog open client={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/ai/oauth-clients/cl-1',
    read: '/api/ai/oauth-clients',
    paged: true,
    useList: useOAuthClients,
  }),
  define({
    name: 'Google calendar app',
    row: makeApp({ id: 'app-1' }),
    theirs: { client_id: '99-x.apps.googleusercontent.com' },
    named: 'Client-ID',
    form: (row) => <GoogleAppEditDialog open app={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/admin/calendar/oauth-clients/app-1',
    read: '/api/admin/calendar/oauth-clients',
    paged: true,
    useList: useAdminCalendar,
  }),
  define({
    name: 'agent',
    row: agent,
    theirs: { model: 'gpt-6-sol' },
    named: 'Modell',
    form: (row) => <AgentDialog open agent={row} connections={[connection]} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: `/api/agents/${agent.id}`,
    read: `/api/agents/${agent.id}`,
  }),
  define({
    name: 'external agent',
    row: makeExternalAgent({ version: 1 }),
    theirs: { status: 'paused' },
    named: 'Status',
    form: (row) => <ExternalAgentDialog open agent={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: `/api/agents/${agent.id}`,
    read: `/api/agents/${agent.id}`,
  }),
  define({
    name: 'personal agent',
    row: agent,
    theirs: { instructions: 'Kurz.' },
    named: 'Anweisungen',
    form: (row) => <PersonalAgentDialog open agent={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: `/api/agents/${agent.id}`,
    read: `/api/agents/${agent.id}`,
  }),
  define({
    name: 'space',
    row: makeSpace({ id: 'sp-1' }),
    theirs: { ai_policy: 'restricted', allowed_locations: ['local'] },
    named: 'KI-Richtlinie',
    form: (row) => <SpaceSettingsDialog open space={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/spaces/sp-1',
    read: '/api/spaces/sp-1',
  }),
  define({
    name: 'group',
    row: group,
    theirs: { description: 'Alle' },
    named: 'Beschreibung',
    form: (row) => <GroupDialog open group={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: `/api/admin/groups/${group.id}`,
    read: `/api/admin/groups/${group.id}`,
  }),
  define({
    name: 'person',
    row: makeUser({ id: 'us-1' }),
    theirs: { system_role: 'admin' },
    named: 'Rolle',
    form: (row) => <EditUserDialog user={row} onClose={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/admin/users/us-1',
    read: '/api/admin/users',
    paged: true,
    useList: useUsers,
  }),
  define({
    name: 'tag',
    row: makeTag({ id: 'tag-1' }),
    theirs: { color: '#ff0000' },
    named: 'Farbe',
    form: (row) => <TagDialog open scope={null} tag={row} onOpenChange={noop} />,
    label: 'Name',
    mine: { name: 'Neu' },
    patch: '/api/tags/tag-1',
    read: '/api/tags',
    paged: true,
    useList: useSystemTags,
  }),
  define({
    name: 'skill',
    row: makeSkillDetail({ id: 'sk-1' }),
    theirs: { content: '# Anders' },
    named: 'Anweisungen (Markdown)',
    form: (row) => <SkillFormDialog open skill={row} onOpenChange={noop} />,
    label: 'Beschreibung',
    mine: { description: 'Neu' },
    patch: '/api/skills/sk-1',
    read: '/api/skills/sk-1',
  }),
  define({
    name: 'mailbox',
    row: makeMailbox({ id: 'box-1' }),
    theirs: { imap_host: 'imap.neu.example' },
    named: 'IMAP-Server',
    form: (row) => <ConnectImap mailbox={row} onDone={noop} onCancel={noop} />,
    label: 'Name (optional)',
    mine: { label: 'Neu' },
    patch: '/api/mailboxes/box-1',
    read: '/api/mailboxes',
    paged: true,
  }),
]

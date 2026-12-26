import { Link } from '@tanstack/react-router'
import { Bot, Hash, UsersRound } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { AgentBadge } from '@/features/agents/AgentBadge'
import { AgentHeaderNote } from '@/features/agents/AgentHeaderNote'
import { agentOf, aloneWithAgent } from '@/features/agents/display'
import { FreshStartButton } from '@/features/agents/FreshStart'
import { useMe } from '@/features/auth/queries'
import type { Conversation, Space } from '@/lib/api'
import { conversationLabel } from '../display'
import { InspectionNotes } from './InspectionNotes'

/** Name and topic of a channel (with its space), or the people of a direct message,
 *  and every time an administrator looked into it (spec 5.5). */
export function ConversationHeader({
  conversation,
  space,
}: {
  conversation: Conversation
  space: Space | undefined
}) {
  const { t } = useTranslation()
  const me = useMe()
  const agent = agentOf(conversation)
  const Icon = agent ? Bot : conversation.kind === 'dm' ? UsersRound : Hash
  return (
    <header className="mb-3 border-b pb-3">
      <div className="flex flex-wrap items-center gap-2">
        <Icon className="size-5 text-muted-foreground" aria-hidden />
        <h1 className="text-xl font-semibold tracking-tight break-words">
          {conversationLabel(t, conversation, me?.user.id).replace(/^# /, '')}
        </h1>
        {agent && <AgentBadge />}
        {conversation.archived_at && (
          <Badge variant="secondary">{t('messaging.channel.archived')}</Badge>
        )}
        {space && (
          <Link
            to="/spaces/$spaceId"
            params={{ spaceId: space.id }}
            className="text-sm text-muted-foreground hover:text-foreground hover:underline"
          >
            {t('messaging.channel.inSpace', { space: space.name })}
          </Link>
        )}
        {agent && aloneWithAgent(conversation, me?.user.id) && (
          <FreshStartButton conversation={conversation} agentName={agent.name} />
        )}
      </div>
      {agent && <AgentHeaderNote agentId={agent.id} />}
      {conversation.topic && (
        <p className="mt-1 text-sm text-muted-foreground">{conversation.topic}</p>
      )}
      <InspectionNotes conversation={conversation} />
    </header>
  )
}

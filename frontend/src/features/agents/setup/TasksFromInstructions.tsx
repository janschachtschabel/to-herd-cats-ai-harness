import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { WandSparkles } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { messagingKeys } from '@/features/messaging/keys'
import { api, unwrap } from '@/lib/api'
import { useOpenAgentDm, type Agent } from '../queries'

/** The tool that sets a task up needs this level. */
const SETS_UP_FROM = 2

/** "Aus den Anweisungen einrichten" (design 2026-12-30, S7): asks the agent, in my DM
 *  with it, to set up the tasks its instructions speak of, and goes there. It proposes
 *  each one as a release; nothing is set up unseen. It reads the stored instructions, so
 *  not while others are typed (`unsaved`). */
export function TasksFromInstructions({ agent, unsaved }: { agent: Agent; unsaved: boolean }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const open = useOpenAgentDm()
  // One press, one message: a retry after a lost answer sends the same one again.
  const [clientId] = useState(() => crypto.randomUUID())
  const ask = useMutation({
    mutationFn: async () => {
      const dm = await open.mutateAsync(agent.id)
      unwrap(
        await api.POST('/api/conversations/{conversation_id}/messages', {
          params: { path: { conversation_id: dm.id } },
          body: {
            body_md: t('automations.agent.fromInstructions.message'),
            parent_id: null,
            client_id: clientId,
            mentions: [],
          },
        }),
      )
      return dm.id
    },
    onSuccess: (conversationId) => {
      void queryClient.invalidateQueries({ queryKey: messagingKeys.messages(conversationId) })
      void navigate({ to: '/c/$conversationId', params: { conversationId } })
    },
  })
  const obstacle = unsaved
    ? 'unsaved'
    : agent.instructions.trim() === ''
      ? 'noInstructions'
      : agent.level < SETS_UP_FROM
        ? 'levelLow'
        : agent.status !== 'active'
          ? 'notActive'
          : null
  return (
    <div className="flex flex-col items-start gap-1">
      <Button
        size="sm"
        variant="outline"
        disabled={obstacle !== null || ask.isPending}
        onClick={() => ask.mutate()}
      >
        <WandSparkles aria-hidden />
        {t('automations.agent.fromInstructions.action')}
      </Button>
      <p className="text-xs text-muted-foreground">
        {t(`automations.agent.fromInstructions.${obstacle ?? 'hint'}`)}
      </p>
      <SaveError error={ask.error} />
    </div>
  )
}

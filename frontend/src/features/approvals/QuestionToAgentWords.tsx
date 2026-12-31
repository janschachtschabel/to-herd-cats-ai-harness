import { useTranslation } from 'react-i18next'
import { useAgentProfile } from '@/features/agents/queries'

/** The AI chat's tool that asks an AI agent in the person's name. */
export const ASKS = 'ask_agent'

/** A question the AI chat wants to put to an agent, in words: to whom, what, and whether
 *  that agent then acts without a release of its own (the server's word, not the call's). */
export function QuestionToAgentWords({
  args,
  onItsOwn,
}: {
  args: Record<string, unknown>
  onItsOwn: boolean
}) {
  const { t } = useTranslation()
  const agent = useAgentProfile(typeof args.agent_id === 'string' ? args.agent_id : null)
  return (
    <>
      {agent.data && <li>{t('approvals.card.words.agent', { value: agent.data.name })}</li>}
      {typeof args.question === 'string' && (
        <li className="whitespace-pre-wrap">
          {t('approvals.card.words.question', { value: args.question })}
        </li>
      )}
      {onItsOwn && <li className="font-medium">{t('approvals.card.words.onItsOwn')}</li>}
    </>
  )
}

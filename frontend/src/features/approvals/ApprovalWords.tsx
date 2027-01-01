import { useTranslation } from 'react-i18next'
import { useSpace } from '@/features/spaces/queries'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import { AutomationWords, SETS_UP } from './AutomationWords'
import { wordsOf } from './display'
import { FileWords, MAKES_FILES } from './FileWords'
import { ASKS, QuestionToAgentWords } from './QuestionToAgentWords'
import type { Approval } from './queries'

/** The space a call names, by its name. Nothing for one the reader cannot open. */
function SpaceWord({ spaceId }: { spaceId: string }) {
  const { t } = useTranslation()
  const space = useSpace(spaceId)
  const nameOf = useSpaceName()
  if (!space.data) return null
  return <li>{t('approvals.card.words.space', { value: nameOf(space.data) })}</li>
}

/** What a call of ours is about, in words: its title, space and new status. Page and
 *  ticket are linked and every argument stands in full below (`ApprovalSubject`). */
export function ApprovalWords({ approval }: { approval: Approval }) {
  const { t } = useTranslation()
  const { title, spaceId, status, zone, onItsOwn } = wordsOf(approval)
  const task = approval.tool === SETS_UP ? approval.args : null
  const question = approval.tool === ASKS ? approval.args : null
  const file = MAKES_FILES.includes(approval.tool) ? approval.args : null
  if (!title && !spaceId && !status && !task && !question) return null
  return (
    <ul className="flex flex-col gap-0.5 text-sm break-words">
      {task && <AutomationWords args={task} zone={zone} />}
      {question && <QuestionToAgentWords args={question} onItsOwn={onItsOwn} />}
      {title && <li>{t('approvals.card.words.title', { value: title })}</li>}
      {file && <FileWords args={file} />}
      {spaceId && <SpaceWord spaceId={spaceId} />}
      {status && <li>{t('approvals.card.words.status', { value: status })}</li>}
    </ul>
  )
}

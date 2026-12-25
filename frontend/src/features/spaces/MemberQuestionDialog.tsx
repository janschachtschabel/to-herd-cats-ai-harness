import { useTranslation } from 'react-i18next'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import type { MemberQuestion } from './memberQuestions'

/** Asks before removing a member, giving „Verwalter“ or lowering one's own role. */
export function MemberQuestionDialog({
  question,
  teamId,
  pending,
  error,
  onConfirm,
  onClose,
}: {
  question: MemberQuestion | null
  /** The team the space belongs to: removing it also ends that. */
  teamId: string | undefined
  pending: boolean
  error: unknown
  onConfirm: (question: MemberQuestion) => void
  onClose: () => void
}) {
  const { t } = useTranslation()
  const name = question?.member.name ?? ''
  const role = question && question.kind !== 'remove' ? t(`roles.${question.role}`) : ''
  const words = question ? `spaces.members.ask.${question.kind}` : 'spaces.members.ask.remove'
  const isTeam = question?.kind === 'remove' && question.member.member_id === teamId
  return (
    <ConfirmDialog
      open={question !== null}
      title={t(`${words}.title`, { name, role })}
      text={t(`${words}.${isTeam ? 'teamText' : 'text'}`, { name, role })}
      confirmLabel={t(`${words}.confirm`, { name, role })}
      destructive={question?.kind === 'remove' || question?.kind === 'lowerOwn'}
      pending={pending}
      error={error}
      onConfirm={() => question && onConfirm(question)}
      onOpenChange={(open) => !open && onClose()}
    />
  )
}

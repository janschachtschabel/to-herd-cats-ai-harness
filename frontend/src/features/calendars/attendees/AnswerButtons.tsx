import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import type { Answer, Attendee } from './queries'

const ANSWERS: Answer[] = ['accepted', 'tentative', 'declined']

/** One's answer to an invitation: three toggle buttons, the current one pressed. */
export function AnswerButtons({
  current,
  pending,
  onAnswer,
}: {
  current: Attendee['response'] | undefined
  pending: boolean
  onAnswer: (answer: Answer) => void
}) {
  const { t } = useTranslation()
  return (
    <div role="group" aria-label={t('calendar.answer.legend')} className="flex flex-wrap gap-2">
      {ANSWERS.map((answer) => (
        <Button
          key={answer}
          type="button"
          size="sm"
          variant={current === answer ? 'default' : 'outline'}
          aria-pressed={current === answer}
          disabled={pending}
          onClick={() => onAnswer(answer)}
        >
          {t(`calendar.answer.${answer}`)}
        </Button>
      ))}
    </div>
  )
}

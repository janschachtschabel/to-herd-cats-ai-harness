import { Link } from '@tanstack/react-router'
import { Clock } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { hasPermission, useMe } from '@/features/auth/queries'

/** Agents answer when asked and work by themselves through tasks: said where agents are
 *  listed, with the way to one's own tasks (Jan, 25 Dec 2026). */
export function TasksHint() {
  const { t } = useTranslation()
  const me = useMe()
  return (
    <p className="mb-4 flex items-start gap-2 rounded-md border p-3 text-sm">
      <Clock className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden />
      <span className="max-w-4xl">
        {t('agents.tasksHint.text')} {hasPermission(me, 'ai.use') && <TasksLink />}
      </span>
    </p>
  )
}

/** The way to one's own tasks with all agents. */
export function TasksLink() {
  const { t } = useTranslation()
  return (
    <Link to="/automations" className="font-medium text-primary underline-offset-4 hover:underline">
      {t('agents.tasksHint.link')}
    </Link>
  )
}

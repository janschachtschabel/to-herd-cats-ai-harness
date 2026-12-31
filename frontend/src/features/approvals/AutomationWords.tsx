import { useTranslation } from 'react-i18next'
import { eventText, scheduleText, termText, type Scheduled } from '@/features/automations/display'
import { useConversation } from '@/features/messaging/queries'
import type { Approval } from './queries'

/** The tool that sets up an automatic task of the person asked. */
export const SETS_UP = 'create_automation'

type Args = NonNullable<Approval['args']>

const text = (args: Args, key: string) => {
  const value = args[key]
  return typeof value === 'string' && value !== '' ? value : null
}

/** When the task would run, as "Meine Aufgaben" would say it. Null for arguments that
 *  do not read as one of the four kinds (all of them stand below anyway). */
function whenOf(args: Args): Scheduled | null {
  const base = {
    next_due_at: null,
    last_run: null,
    cron: text(args, 'cron'),
    interval_minutes: null,
    active_days: null,
    active_from: null,
    active_until: null,
    event_type: null,
  }
  if (args.kind === 'recurring' && base.cron) return { ...base, kind: 'recurring' }
  if (args.kind === 'heartbeat' && typeof args.interval_minutes === 'number') {
    const days = Array.isArray(args.active_days)
      ? args.active_days.filter((day): day is number => typeof day === 'number')
      : []
    return {
      ...base,
      kind: 'heartbeat',
      interval_minutes: args.interval_minutes,
      active_days: days.length > 0 ? days : [1, 2, 3, 4, 5, 6, 7],
      active_from: text(args, 'active_from') ?? '00:00',
      active_until: text(args, 'active_until') ?? '00:00',
    }
  }
  return null
}

function ChannelWord({ id, words }: { id: string; words: 'watches' | 'reports' | 'listens' }) {
  const { t } = useTranslation()
  const channel = useConversation(id)
  if (!channel.data?.name) return null
  return <li>{t(`approvals.card.words.${words}`, { value: `#${channel.data.name}` })}</li>
}

/** An automatic task an agent wants to set up, in words: what it would do, when, and
 *  the channels it listens to and answers in. `zone` is the one the server says will apply,
 *  also when the call names none. The space stands beside it (`ApprovalWords`), and every
 *  argument in full below. */
export function AutomationWords({ args, zone }: { args: Args; zone: string | null }) {
  const { t, i18n } = useTranslation()
  const instruction = text(args, 'instruction')
  const at = text(args, 'at')
  const event = text(args, 'event_type')
  const scheduled = whenOf(args)
  let when = scheduled && scheduleText(t, scheduled, i18n.language)
  if (args.kind === 'once' && at) {
    when = t('automations.schedule.once', { at: termText(t, at, i18n.language, null) })
  }
  if (args.kind === 'event' && event) {
    when = t('automations.schedule.event', { event: eventText(t, event) })
  }
  const watches = text(args, 'channel_id')
  const reports = text(args, 'report_to_channel_id')
  // A rule about messages that answers in a channel listens in that very one.
  const listens = event === 'message.posted'
  return (
    <>
      {instruction && (
        <li className="whitespace-pre-wrap">
          {t('approvals.card.words.instruction', { value: instruction })}
        </li>
      )}
      {when && <li>{t('approvals.card.words.when', { value: when })}</li>}
      {scheduled && zone && <li>{t('approvals.card.words.zone', { value: zone })}</li>}
      {watches && !reports && <ChannelWord id={watches} words="watches" />}
      {reports && <ChannelWord id={reports} words={listens ? 'listens' : 'reports'} />}
    </>
  )
}

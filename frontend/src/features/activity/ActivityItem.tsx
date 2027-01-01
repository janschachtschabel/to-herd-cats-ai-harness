import {
  AtSign,
  BellRing,
  CalendarCheck,
  CalendarClock,
  CalendarOff,
  CalendarPlus,
  CalendarSearch,
  Check,
  ClipboardCheck,
  DatabaseBackup,
  Eye,
  FilePen,
  ChevronRight,
  HardDrive,
  MailWarning,
  MessageCircleQuestion,
  MessageSquare,
  MessageSquareReply,
  OctagonAlert,
  RefreshCwOff,
  ScrollText,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  UserPlus,
} from 'lucide-react'
import { useNavigate } from '@tanstack/react-router'
import type { TFunction } from 'i18next'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { AgentBadge } from '@/features/agents/AgentBadge'
import { useMe } from '@/features/auth/queries'
import {
  CalendarDetails,
  CalendarSentence,
  calendarTarget,
  SyncDetails,
  SyncSentence,
} from './CalendarSentences'
import { driveTarget, mailTarget, pageTarget, syncTarget } from './syncTarget'
import { useViewerZone } from '@/features/calendars/zone'
import { AutomationSentence, ReviewDueSentence } from './Sentences'
import { driveText, mailText, signupText } from './wording'
import { conversationLabel } from '@/features/messaging/display'
import { plainMentions } from '@/features/messaging/mentions'
import { toolText } from '@/features/runs/display'
import { plainSnippet } from '@/features/search/snippet'
import { messageTarget, useOpenMessage } from '@/features/messaging/targets'
import { When } from '@/features/shared/When'
import type { ActivityEntry } from '@/lib/api'
import { cn } from '@/lib/utils'
import { useMarkActivityDone, useMarkActivityRead } from './queries'

const REASON_ICONS: Record<ActivityEntry['reason'], typeof AtSign> = {
  mention: AtSign,
  reply: MessageSquareReply,
  assignment: UserCheck,
  ticket_comment: MessageSquare,
  proposal: FilePen,
  approval: ShieldCheck,
  question: MessageCircleQuestion,
  run_stopped: OctagonAlert,
  skill_proposal: ScrollText,
  automation: CalendarClock,
  review_due: ClipboardCheck,
  signup: UserPlus,
  totp_locked: ShieldAlert,
  invitation: CalendarPlus,
  invite_reply: CalendarCheck,
  event_reminder: BellRing,
  calendar_paused: CalendarOff,
  calendar_sync: RefreshCwOff,
  event_proposal: CalendarSearch,
  drive_reconnect: HardDrive,
  mail_paused: MailWarning,
  backup_drive: DatabaseBackup,
  page_watch: Eye,
}

/** Where an entry happened, for its sentence: its conversation, or where a proposal
 *  without a thread belongs. */
function whereOf(
  t: TFunction,
  entry: ActivityEntry,
  meId: string | undefined,
  spaceNames: ReadonlyMap<string, string>,
): string {
  // A page thread has no name here: „in einer Seitendiskussion“, not „in Diskussion“.
  if (entry.conversation?.kind === 'thread_page') return t('activity.pageDiscussionWhere')
  if (entry.conversation) return conversationLabel(t, entry.conversation, meId)
  if (entry.skill_proposal) {
    const spaceId = entry.skill_proposal.space_id
    if (!spaceId) return t('activity.skillProposalWhere.org')
    return spaceNames.get(spaceId) ?? t('activity.skillProposalWhere.space')
  }
  return t('activity.proposalWhere')
}

/** One entry of the activity: its sentence, details, „Öffnen“ (its area is the whole
 *  row) and its tick, „als erledigt markieren“; unread, a dot and a stronger text. What else can be pressed in a row lies above that area. */
export function ActivityItem({
  entry,
  spaceNames,
}: {
  entry: ActivityEntry
  spaceNames: ReadonlyMap<string, string>
}) {
  const { t } = useTranslation()
  const sentenceId = useId()
  const me = useMe()
  const open = useOpenMessage()
  const navigate = useNavigate()
  const read = useMarkActivityRead(entry.id)
  const done = useMarkActivityDone(entry.id)
  const unread = !entry.read_at && !entry.done_at
  const Icon = REASON_ICONS[entry.reason]
  const where = whereOf(t, entry, me?.user.id, spaceNames)
  // A mail taken into a ticket's thread is the installation's (M11 task 15a): worded.
  const intake = entry.author?.type === 'system'
  const author = intake ? t('messaging.mail.intake') : (entry.author?.name ?? null)
  const calendar = calendarTarget(entry, useViewerZone())
  const sync = syncTarget(entry)
  const provider = driveTarget(entry) ?? mailTarget(entry) ?? pageTarget(entry)
  const opens = Boolean(
    calendar ||
    sync ||
    provider ||
    (entry.conversation && entry.message_id) ||
    entry.skill_proposal ||
    entry.proposal ||
    entry.automation ||
    entry.account ||
    entry.reason === 'backup_drive',
  )

  const go = () => {
    if (!entry.read_at) read.mutate()
    if (entry.conversation && entry.message_id) {
      open(messageTarget(entry.conversation, entry.message_id, entry.parent_id))
    } else if (calendar) {
      void navigate({ to: '/calendar', search: calendar })
    } else if (sync) {
      void navigate({ to: sync })
    } else if (provider) {
      void navigate(provider)
    } else if (entry.skill_proposal) {
      const proposalId = entry.skill_proposal.id
      void navigate({ to: '/skill-proposals/$proposalId', params: { proposalId } })
    } else if (entry.reason === 'totp_locked') {
      void navigate({ to: '/profile' })
    } else if (entry.reason === 'backup_drive') {
      void navigate({ to: '/admin/backup' })
    } else if (entry.account) {
      void navigate({ to: '/admin/users', search: { filter: 'pending' } })
    } else if (entry.automation) {
      const automationId = entry.automation.id
      void navigate({ to: '/automations/$automationId', params: { automationId } })
    } else if (entry.proposal) {
      const { id: proposalId, space_id: spaceId } = entry.proposal
      void navigate({
        to: '/spaces/$spaceId/proposals/$proposalId',
        params: { spaceId, proposalId },
      })
    }
  }

  return (
    <li
      className={cn(
        'relative flex items-start gap-3 px-3 py-3',
        opens && 'hover:bg-accent/50',
        // Done: a muted ground and its badge, never a lowered opacity, which would
        // take muted text below 4.5:1 (review G4-7).
        !unread && entry.done_at && 'bg-muted/50',
      )}
    >
      <span
        aria-hidden
        className={cn('mt-1.5 -mr-1 size-2 shrink-0 rounded-full', unread && 'bg-primary')}
      />
      <Icon className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden />
      <div className="min-w-0 flex-1">
        <p id={sentenceId} className={cn('text-sm', unread && 'font-medium')}>
          {unread && <span className="sr-only">{t('activity.unread')} </span>}
          {entry.reason === 'automation' ? (
            <AutomationSentence entry={entry} />
          ) : entry.reason === 'review_due' ? (
            <ReviewDueSentence entry={entry} />
          ) : entry.reason === 'signup' ? (
            signupText(t, entry)
          ) : entry.reason === 'totp_locked' ? (
            t('activity.totpLocked')
          ) : entry.reason === 'backup_drive' ? (
            t('activity.backupDrive')
          ) : entry.reason === 'calendar_sync' ? (
            <SyncSentence entry={entry} />
          ) : entry.reason === 'drive_reconnect' ? (
            driveText(t, entry, spaceNames)
          ) : entry.reason === 'mail_paused' ? (
            mailText(t, entry, spaceNames)
          ) : entry.reason === 'calendar_paused' ? (
            t('activity.subscriptionPaused', { host: entry.calendar_subscription?.host ?? '' })
          ) : entry.reason === 'invitation' ||
            entry.reason === 'invite_reply' ||
            entry.reason === 'event_reminder' ? (
            <CalendarSentence entry={entry} />
          ) : (
            <>
              <span className="font-medium">{author ?? t('messaging.message.unknownAuthor')}</span>{' '}
              {entry.author?.type === 'agent' && (
                <>
                  <AgentBadge />{' '}
                </>
              )}
              {t(`activity.reasons.${entry.reason}`, {
                where: entry.page?.space_name ?? where,
                title: entry.page?.title ?? entry.event_proposal?.title,
              })}
            </>
          )}
        </p>
        <div className="relative z-10 w-fit max-w-full">
          <CalendarDetails entry={entry} />
        </div>
        <SyncDetails entry={entry} />
        {entry.snippet && (
          <p className="mt-0.5 line-clamp-2 text-sm text-muted-foreground">
            {intake
              ? entry.snippet
              : entry.reason === 'approval'
                ? toolText(t, entry.snippet)
                : plainSnippet(plainMentions(entry.snippet))}
          </p>
        )}
        <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <When at={entry.created_at} />
          {entry.done_at && <Badge variant="secondary">{t('activity.done')}</Badge>}
        </p>
      </div>
      <div className="flex shrink-0 gap-1">
        {opens && (
          <Button
            size="sm"
            variant="ghost"
            aria-describedby={sentenceId}
            // A pressed button moves, and a moved one is the frame of its own `after`: the
            // area would shrink under the pointer and the click be lost.
            className="static translate-none! after:absolute after:inset-0"
            onClick={go}
          >
            {/* On a phone the sentence needs the room: the sign, and the word read out. */}
            <ChevronRight aria-hidden className="sm:hidden" />
            <span className="max-sm:sr-only">{t('activity.open')}</span>
          </Button>
        )}
        {!entry.done_at && (
          <Button
            size="icon-sm"
            variant="ghost"
            className="relative z-10"
            onClick={() => done.mutate()}
            disabled={done.isPending}
            aria-label={author ? t('activity.markDone', { author }) : t('activity.markDoneEntry')}
          >
            <Check aria-hidden />
          </Button>
        )}
      </div>
    </li>
  )
}

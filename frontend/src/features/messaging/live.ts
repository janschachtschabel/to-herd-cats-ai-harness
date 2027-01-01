import { useQueryClient, type InfiniteData, type QueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo } from 'react'
import type { Conversation, Page } from '@/lib/api'
import { userKeys } from '@/features/admin/users/queries'
import { assistantKeys } from '@/features/assistant/keys'
import { agentKeys } from '@/features/agents/keys'
import { approvalKeys } from '@/features/approvals/queries'
import { automationEventKeys, automationKeys } from '@/features/automations/queries'
import { backupKeys } from '@/features/backup/queries'
import { boardEventKeys, boardKeys } from '@/features/boards/keys'
import { calendarKeys, COUNTED_CALENDAR_ROOTS } from '@/features/calendars/keys'
import { calendarEventKeys } from '@/features/calendars/live'
import { driveKeys, GOOGLE_ROOT } from '@/features/drive/keys'
import { COPIES_ROOT } from '@/features/backup/drive/keys'
import { MAIL_PROVIDER_ROOT, mailKeys } from '@/features/mail/keys'
import { noteRunProgress } from '@/features/agents/live'
import { peopleKeys } from '@/features/people/queries'
import { proposalEventKeys } from '@/features/proposals/live'
import { proposalKeys } from '@/features/proposals/queries'
import { skillProposalKeys } from '@/features/skills/proposals/queries'
import { skillKeys } from '@/features/skills/queries'
import { quickKeys } from '@/features/quick/queries'
import { ticketKeys } from '@/features/tickets/keys'
import { orderEventKeys, sprintEventKeys, ticketEventKeys } from '@/features/tickets/live'
import { useLive, type LiveEvent } from '@/lib/live'
import { activityKeys, messagingKeys } from './keys'

type Key = readonly unknown[]

/** How long events are gathered before their queries are refreshed: a burst of
 *  messages refreshes each query once, not once per message. */
export const COALESCE_MS = 250

/** Every query (`access.changed`: what one may see has changed) but those that ask a
 *  provider or count against the person's limit (`ASKS_A_PROVIDER`): the server judges
 *  them again when she asks again (review M11 R7-1; the calendar's, G4-6). */
const EVERYTHING: Key = []
const ASKS_A_PROVIDER: ReadonlySet<unknown> = new Set([
  GOOGLE_ROOT,
  MAIL_PROVIDER_ROOT,
  COPIES_ROOT,
  ...COUNTED_CALENDAR_ROOTS,
])

/** An open chat with the AI that has no title yet: its first message gives it one. */
function isUntitledChat(queryClient: QueryClient, id: string): boolean {
  const open = queryClient.getQueryData<Conversation>(messagingKeys.conversation(id))
  return open?.chat === true && open.title === null
}

function isKnownChannel(queryClient: QueryClient, conversationId: string): boolean {
  const data = queryClient.getQueryData<InfiniteData<Page<Conversation>>>(messagingKeys.channels)
  return data?.pages?.some((page) => page.items.some((c) => c.id === conversationId)) ?? false
}

/** Which queries an event makes stale. Content is never taken from the event: the
 *  marked queries refetch through the API, which checks the rights again. */
export function keysFor(queryClient: QueryClient, event: LiveEvent): Key[] {
  const conversation = event.conversationId
  switch (event.type) {
    case 'resync':
      return [
        messagingKeys.all,
        activityKeys.all,
        ticketKeys.all,
        agentKeys.runs,
        agentKeys.allRunEvents,
        assistantKeys.all,
        proposalKeys.all,
        approvalKeys.all,
        skillProposalKeys.all,
        automationKeys.lists,
        automationKeys.details,
        automationKeys.allFirings,
        backupKeys.all,
        calendarKeys.all,
        driveKeys.all,
        mailKeys.all,
        peopleKeys.all,
        boardKeys.all,
        quickKeys.all,
      ]
    case 'access.changed':
      // Reload whatever is shown; what is gone answers 404 and is dropped.
      return [EVERYTHING]
    case 'message.created':
    case 'message.updated':
    case 'message.deleted': {
      if (!conversation) return []
      const keys: Key[] = [messagingKeys.messages(conversation), messagingKeys.unread]
      if (event.parentId) keys.push(messagingKeys.replies(conversation, event.parentId))
      keys.push(messagingKeys.message(conversation))
      // A direct message moves up its list (or appears: someone wrote to me first).
      if (!isKnownChannel(queryClient, conversation)) {
        keys.push(messagingKeys.dms, assistantKeys.chats)
      }
      if (isUntitledChat(queryClient, conversation)) {
        keys.push(messagingKeys.conversation(conversation))
      }
      // An agent's answer or stop notice: the run shown with progress is done.
      if (event.type === 'message.created') keys.push(agentKeys.runs, agentKeys.allRunEvents)
      return keys
    }
    case 'reaction.changed':
      if (!conversation) return []
      return [
        messagingKeys.messages(conversation),
        messagingKeys.replies(conversation),
        messagingKeys.message(conversation),
      ]
    case 'conversation.read':
      return conversation
        ? [messagingKeys.unread, messagingKeys.readPosition(conversation)]
        : [messagingKeys.unread]
    case 'channel.changed':
      return conversation
        ? [messagingKeys.channels, messagingKeys.conversation(conversation)]
        : [messagingKeys.channels]
    case 'dm.inspected':
      return conversation ? [messagingKeys.conversation(conversation)] : []
    case 'notification.created':
      // A new release card comes with an activity entry for the person asked; an
      // account awaiting approval with one for each user administrator; an agent's
      // event proposal with one for its person (review R19-11); a mailbox that turned
      // to be connected again with `mail_paused` for its people (M11 task 16).
      return [
        activityKeys.all,
        approvalKeys.mine,
        userKeys.all,
        calendarKeys.proposals,
        mailKeys.mailboxes,
      ]
    case 'activity.changed':
      // A proposal decided or gone leaves the calendar's strip with its entry.
      return [activityKeys.all, calendarKeys.proposals]
    case 'ticket.created':
    case 'ticket.updated':
      // Its timeline entries arrive as `message.created` in the ticket's thread; a due
      // day shows in the calendar's overlays.
      return [...ticketEventKeys(queryClient, event.ticketId, event.spaceId), calendarKeys.overlays]
    case 'ticket.ordered':
      return orderEventKeys(event.spaceId)
    case 'sprint.changed':
      return [...sprintEventKeys(queryClient, event.spaceId), calendarKeys.overlays]
    case 'run.progress':
      return event.runId ? [agentKeys.run(event.runId), agentKeys.runEvents(event.runId)] : []
    case 'proposal.changed':
      return proposalEventKeys(event)
    case 'skill_proposal.changed':
      // Made or decided (for whoever decides it, or its author): the proposals, and the
      // skills an accepted one changed.
      return [skillProposalKeys.all, skillKeys.all]
    case 'automation.changed':
      // A next term (or a pause) shows in the calendar's overlays too.
      return [...automationEventKeys(event.automationId ?? null), calendarKeys.overlays]
    case 'backup.changed':
      return [backupKeys.all]
    case 'calendar.changed':
      // Ids only: the calendar views refetch what they show (the server judges).
      return calendarEventKeys(event.spaceId)
    case 'event.invited':
      // An invitation reaches someone outside the space too, who gets no
      // `calendar.changed`: every calendar view refetches; its activity entry comes as
      // `notification.created`.
      return [calendarKeys.all]
    case 'mail.changed':
      // A mailbox changed (ids only, review M11 R16-5): the mailboxes, its drafts and
      // the tickets' „Aus E-Mail“ lists read again; nothing that asks a mail server.
      return [
        mailKeys.mailboxes,
        ...(event.mailboxId ? [mailKeys.mailboxDrafts(event.mailboxId)] : []),
        mailKeys.refs,
      ]
    case 'board.changed':
      return boardEventKeys(event.spaceId, event.boardId ?? null)
    case 'drive.changed':
      // A link made, changed or gone in the space (ids only): the lists of links read
      // again; nothing that asks Google is asked again on its own.
      return [driveKeys.links]
    case 'card.changed':
      // A run's card was decided, answered or settled (ran or stale): the cards, the
      // run, and their messages.
      return [
        approvalKeys.all,
        agentKeys.runs,
        agentKeys.allRunEvents,
        ...(conversation
          ? [messagingKeys.messages(conversation), messagingKeys.replies(conversation)]
          : []),
      ]
  }
}

function refresh(queryClient: QueryClient, keys: Iterable<Key>): void {
  for (const key of keys) {
    if (key.length === 0) {
      void queryClient.invalidateQueries({
        predicate: (query) => !ASKS_A_PROVIDER.has(query.queryKey[0]),
      })
    } else void queryClient.invalidateQueries({ queryKey: [...key] })
  }
}

/** Marks an event's queries stale at once. */
export function invalidateFor(queryClient: QueryClient, event: LiveEvent): void {
  refresh(queryClient, keysFor(queryClient, event))
}

/** Gathers the events of COALESCE_MS and then refreshes each of their queries once. */
export function createCoalescer(queryClient: QueryClient, windowMs = COALESCE_MS) {
  const waiting = new Map<string, Key>()
  let timer: ReturnType<typeof setTimeout> | undefined
  const flush = () => {
    timer = undefined
    const keys = [...waiting.values()]
    waiting.clear()
    refresh(queryClient, keys)
  }
  return {
    add(event: LiveEvent): void {
      for (const key of keysFor(queryClient, event)) waiting.set(JSON.stringify(key), key)
      if (timer === undefined && waiting.size > 0) timer = setTimeout(flush, windowMs)
    },
    stop(): void {
      clearTimeout(timer)
      timer = undefined
      waiting.clear()
    },
  }
}

/** This tab's live updates: one stream, mounted once by the shell. */
export function useLiveUpdates(): void {
  const queryClient = useQueryClient()
  const coalescer = useMemo(() => createCoalescer(queryClient), [queryClient])
  useEffect(() => () => coalescer.stop(), [coalescer])
  const onEvent = useCallback(
    (event: LiveEvent) => {
      noteRunProgress(queryClient, event)
      coalescer.add(event)
    },
    [coalescer, queryClient],
  )
  useLive(onEvent)
}

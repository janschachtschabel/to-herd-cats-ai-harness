import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { activityKeys } from '@/features/messaging/keys'
import { api, unwrap, type Schemas } from '@/lib/api'
import { calendarKeys } from '../keys'
import { retryCalendar } from '../queries'

export type EventProposal = Schemas['EventProposalOut']
export type Decision = 'accept' | 'reject'

/** One's open proposals whose event reaches into `[from, to)` (plan M10 task 19): an
 *  agent's run proposed them to her alone; the first 100 (a view holds few). */
export function useProposals(range: { from: string; to: string }) {
  return useQuery({
    queryKey: calendarKeys.proposalRange(range),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/calendar/proposals', {
          params: { query: { from: range.from, to: range.to, limit: 100 } },
        }),
      ).items,
    retry: retryCalendar,
  })
}

/** Accepts (the event is made as hers, with her rights now) or rejects a proposal at
 *  the version read. Either way the proposals, the windows and the activity are asked
 *  again; a refusal (409: decided, expired or changed) reads the proposals again. */
export function useDecideProposal() {
  const queryClient = useQueryClient()
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: calendarKeys.proposals })
    void queryClient.invalidateQueries({ queryKey: activityKeys.all })
  }
  return useMutation({
    mutationFn: async ({ proposal, decision }: { proposal: EventProposal; decision: Decision }) => {
      const options = {
        params: { path: { proposal_id: proposal.id } },
        body: { version: proposal.version },
      }
      if (decision === 'accept') {
        unwrap(await api.POST('/api/calendar/proposals/{proposal_id}/accept', options))
      } else {
        unwrap(await api.POST('/api/calendar/proposals/{proposal_id}/reject', options))
      }
      return decision
    },
    onSuccess: (decision) => {
      refresh()
      if (decision === 'accept')
        void queryClient.invalidateQueries({ queryKey: calendarKeys.windows })
    },
    onError: refresh,
  })
}

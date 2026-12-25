import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { agentKeys } from '@/features/agents/keys'
import { api, unwrap, type Schemas } from '@/lib/api'
import { assistantKeys } from '../keys'

export type AssistantSettings = Schemas['AssistantSettingsOut']

/** Below the agents' lists: whatever changes an agent's tools or skills reads this again,
 *  as an area's mode is nothing but its tools. */
const settingsKey = [...agentKeys.list, 'assistant'] as const

export function useAssistantSettings() {
  return useQuery({
    queryKey: settingsKey,
    queryFn: async () => unwrap(await api.GET('/api/admin/assistant')),
  })
}

export function useSaveAssistantSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['AssistantSettingsIn']) =>
      unwrap(await api.PUT('/api/admin/assistant', { body })),
    onSuccess: (saved) => queryClient.setQueryData(settingsKey, saved),
    onSettled: (saved) => {
      void queryClient.invalidateQueries({ queryKey: settingsKey })
      void queryClient.invalidateQueries({ queryKey: assistantKeys.all })
      if (saved?.agent_id) {
        void queryClient.invalidateQueries({ queryKey: agentKeys.detail(saved.agent_id) })
      }
    },
  })
}

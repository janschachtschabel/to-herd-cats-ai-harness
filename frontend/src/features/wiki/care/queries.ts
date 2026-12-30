import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'

export type Care = Schemas['CareOut']
export type CareMode = Schemas['CareMode']

const careKey = (spaceId: string) => ['wiki', 'care', spaceId] as const

/** Which AI member keeps the space's wiki, and whether I may set one up. */
export function useCare(spaceId: string) {
  return useQuery({
    queryKey: careKey(spaceId),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/spaces/{space_id}/care', { params: { path: { space_id: spaceId } } }),
      ),
  })
}

/** The AI member, its pages and its tasks in one step: nearly every list may show them. */
export function useSetUpCare(spaceId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (mode: CareMode) =>
      unwrap(
        await api.POST('/api/spaces/{space_id}/care', {
          params: { path: { space_id: spaceId } },
          body: { mode },
        }),
      ),
    onSuccess: (care) => {
      queryClient.setQueryData(careKey(spaceId), care)
      void queryClient.invalidateQueries()
    },
    onError: () => void queryClient.invalidateQueries({ queryKey: careKey(spaceId) }),
  })
}

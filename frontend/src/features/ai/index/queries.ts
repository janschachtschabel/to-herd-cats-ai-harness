import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap } from '@/lib/api'
import { aiKeys } from '../keys'

/** While a generation builds, its progress is asked for again this often. */
export const BUILDING_POLL_MS = 5_000

/** The semantic index's state (`ai.manage`): the fixed model, whether this server holds
 *  it, and the generations (ready, building) with their progress. Polled while one
 *  builds. */
export function useEmbeddingIndex() {
  return useQuery({
    queryKey: aiKeys.embeddingIndex,
    queryFn: async () => unwrap(await api.GET('/api/ai/embedding-index')),
    refetchInterval: (query) =>
      query.state.data?.generations.some((g) => g.state === 'building') ? BUILDING_POLL_MS : false,
  })
}

/** „Neu indexieren“: a new generation beside the ready one (409 while one builds or
 *  without the model). The answer is the new state. */
export function useReindex() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => unwrap(await api.POST('/api/ai/embedding-index')),
    onSuccess: (state) => queryClient.setQueryData(aiKeys.embeddingIndex, state),
    onSettled: () => queryClient.invalidateQueries({ queryKey: aiKeys.embeddingIndex }),
  })
}

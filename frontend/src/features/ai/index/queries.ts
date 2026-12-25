import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { aiKeys } from '../keys'

/** While a generation builds, its progress is asked for again this often. */
export const BUILDING_POLL_MS = 5_000
/** While the model is being fetched, and until it is decided whether it loads. */
export const INSTALLING_POLL_MS = 2_000
/** While the model is here but does not load: the server tries again by itself. */
export const NOT_LOADED_POLL_MS = 60_000

/** How long until the state is asked for again: often while the model comes or loads, less so
 *  while a generation builds or is about to (the model is here, the worker begins by
 *  itself), else not at all. */
export function pollDelay(state: Schemas['EmbeddingIndexOut'] | undefined): number | false {
  if (!state) return false
  if (state.install.running || state.install.loading) return INSTALLING_POLL_MS
  if (state.generations.some((g) => g.state === 'building')) return BUILDING_POLL_MS
  if (!state.model_present) return false
  if (state.install.load_problem) return NOT_LOADED_POLL_MS
  return !state.generations.some((g) => g.matches) ? BUILDING_POLL_MS : false
}

/** The semantic index's state (`ai.manage`): the fixed model, whether this server holds
 *  it, how its installation goes, and the generations (ready, building) with their
 *  progress. Polled while something moves (`pollDelay`). */
export function useEmbeddingIndex() {
  return useQuery({
    queryKey: aiKeys.embeddingIndex,
    queryFn: async () => unwrap(await api.GET('/api/ai/embedding-index')),
    refetchInterval: (query) => pollDelay(query.state.data),
  })
}

/** A change whose answer is the new state. */
function useIndexMutation(change: () => Promise<Schemas['EmbeddingIndexOut']>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: change,
    onSuccess: (state) => queryClient.setQueryData(aiKeys.embeddingIndex, state),
    onSettled: () => queryClient.invalidateQueries({ queryKey: aiKeys.embeddingIndex }),
  })
}

/** „Neu indexieren“: a new generation beside the ready one (409 while one builds or
 *  without the model). */
export const useReindex = () =>
  useIndexMutation(async () => unwrap(await api.POST('/api/ai/embedding-index')))

/** Begins fetching the model on the server (409 `embedding_model.*`). */
export const useInstallModel = () =>
  useIndexMutation(async () => unwrap(await api.POST('/api/ai/embedding-index/model')))

/** Ends a fetch that runs; one that ended meanwhile keeps its model. */
export const useCancelInstall = () =>
  useIndexMutation(async () => unwrap(await api.POST('/api/ai/embedding-index/model/cancel')))

/** Has a model that did not load tried again. */
export const useLoadModel = () =>
  useIndexMutation(async () => unwrap(await api.POST('/api/ai/embedding-index/model/load')))

/** Deletes the installed model. */
export const useRemoveModel = () =>
  useIndexMutation(async () => unwrap(await api.DELETE('/api/ai/embedding-index/model')))

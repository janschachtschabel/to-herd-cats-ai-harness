import { useQueries, type QueryClient, type QueryKey } from '@tanstack/react-query'
import { api, unwrap } from '@/lib/api'
import type { ChatFile } from './store'

/** How a chat file stands: the AI can read it only once it was converted to text. */
export type Reading = 'uploading' | 'refused' | 'converting' | 'readable' | 'unreadable' | 'locked'

const FIRST_MS = 1_000
const LONGEST_MS = 30_000
/** After so many answers without a result sending is not held back any longer: without
 *  a worker, or with a long queue, one would wait for ever. */
export const PATIENCE = 5

interface Asked {
  state: string | undefined
  answers: number
}

/** `asked`: the last answer about the conversion, if there was one. */
export function readingOf(file: ChatFile, asked?: Asked): Reading {
  if (file.error) return 'refused'
  if (!file.attachment) return 'uploading'
  if (file.locked || file.attachment.no_ai) return 'locked'
  const conversion = file.attachment.conversion
  if (!conversion || conversion.switched_off) return 'unreadable'
  const state = asked?.state ?? conversion.state
  if (state === 'done') return 'readable'
  return state === 'failed' ? 'unreadable' : 'converting'
}

/** Whether the message has to wait for this file. */
function holdsBack(reading: Reading, asked: Asked | undefined): boolean {
  return reading === 'uploading' || (reading === 'converting' && (asked?.answers ?? 0) < PATIENCE)
}

/** Follows each file until it is converted, asking less and less often. */
export function useReadings(files: readonly ChatFile[]) {
  const answers = useQueries({
    queries: files.map((file) => ({
      queryKey: ['wiki', 'attachment-conversion', file.attachment?.id ?? file.key] as const,
      queryFn: async ({ client, queryKey }: { client: QueryClient; queryKey: QueryKey }) => {
        const before = client.getQueryData<Asked>(queryKey)?.answers ?? 0
        const found = unwrap(
          await api.GET('/api/attachments/{attachment_id}/markdown', {
            params: { path: { attachment_id: file.attachment?.id ?? '' } },
          }),
        )
        return { state: found.state as string, answers: before + 1 }
      },
      enabled: readingOf(file) === 'converting',
      retry: false,
      refetchInterval: ({ state }: { state: { data?: Asked; status: string } }) =>
        state.status === 'error' || (state.data && state.data.state !== 'queued')
          ? (false as const)
          : Math.min(FIRST_MS * 2 ** (state.data?.answers ?? 0), LONGEST_MS),
    })),
  })
  // A failed asking counts as patience spent: it never holds the message for good.
  const asked = answers.map((a): Asked | undefined =>
    a.isError ? { state: a.data?.state, answers: PATIENCE } : a.data,
  )
  const readings = files.map((file, i) => readingOf(file, asked[i]))
  return { readings, waiting: readings.some((reading, i) => holdsBack(reading, asked[i])) }
}

import { skipToken, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { uploadAttachment } from '@/features/wiki/attachments/queries'
import { filesKey } from '@/features/wiki/files/queries'
import { api, unwrap, type Attachment } from '@/lib/api'
import { onceAdmitted } from '@/lib/rateLimit'
import { whileSignedIn } from '@/lib/signedIn'

/** A file put into a chat: on its way, refused, or stored in one's own space. */
export interface ChatFile {
  key: string
  name: string
  attachment: Attachment | null
  /** The chat does not read what lies in the place it went to (the page is locked, or the
   *  space is closed to the model that answers me). */
  locked: boolean
  error: unknown
}

const filesOf = (chatId: string) => ['chat-files', chatId] as const
let counter = 0

/** The files waiting to go out with the next message of a chat. Kept beside the queries,
 *  not in the view, so an upload goes on while one looks elsewhere, and all of it goes
 *  with everything else when somebody signs out. */
export function useChatFiles(chatId: string, spaceId: string | undefined) {
  const queryClient = useQueryClient()
  const { data } = useQuery<ChatFile[]>({
    queryKey: filesOf(chatId),
    queryFn: skipToken,
    staleTime: Infinity,
    gcTime: Infinity,
  })
  return {
    files: data ?? [],
    add: (files: readonly File[]) => {
      if (spaceId) void upload(queryClient, chatId, spaceId, files)
    },
    remove: (key: string) => change(queryClient, chatId, (now) => now.filter((f) => f.key !== key)),
    clear: () => change(queryClient, chatId, () => []),
  }
}

function change(
  queryClient: QueryClient,
  chatId: string,
  next: (now: ChatFile[]) => ChatFile[],
): void {
  queryClient.setQueryDefaults(['chat-files'], { gcTime: Infinity })
  queryClient.setQueryData<ChatFile[]>(filesOf(chatId), (now) => next(now ?? []))
}

/** One after the other onto the page for loose files of one's own space; a refused one
 *  stops none of the others. */
async function upload(
  queryClient: QueryClient,
  chatId: string,
  spaceId: string,
  files: readonly File[],
) {
  const session = whileSignedIn()
  const waiting = { signal: session }
  const entries = files.map((file) => ({ file, key: `f${++counter}` }))
  change(queryClient, chatId, (now) => [
    ...now,
    ...entries.map(({ file, key }) => ({
      key,
      name: file.name,
      attachment: null,
      locked: false,
      error: null,
    })),
  ])
  const settle = (key: string, found: Partial<ChatFile>) => {
    if (session.aborted) return
    change(queryClient, chatId, (now) => now.map((f) => (f.key === key ? { ...f, ...found } : f)))
  }
  for (const { file, key } of entries) {
    if (session.aborted) return
    // Taken out again before its turn: never sent.
    const waits = queryClient.getQueryData<ChatFile[]>(filesOf(chatId))
    if (!waits?.some((f) => f.key === key)) continue
    try {
      const page = await onceAdmitted(() => loosePage(spaceId), waiting)
      const attachment = await uploadAttachment(page.page_id, file, waiting)
      settle(key, { attachment, locked: page.no_ai })
    } catch (error) {
      settle(key, { error })
    }
  }
  void queryClient.invalidateQueries({ queryKey: filesKey })
  void queryClient.invalidateQueries({ queryKey: ['wiki', 'attachments'] })
}

async function loosePage(spaceId: string) {
  return unwrap(
    await api.POST('/api/spaces/{space_id}/files/page', {
      params: { path: { space_id: spaceId } },
    }),
  )
}

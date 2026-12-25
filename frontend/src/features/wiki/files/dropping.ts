import { skipToken, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { isLimited, onceAdmitted } from '@/lib/rateLimit'
import { isPersonChanged, whileSignedIn } from '@/lib/signedIn'
import { uploadAttachment } from '../attachments/queries'
import { invalidateTree } from '../queries'
import { filesKey } from './queries'

type LoosePage = Pick<Schemas['FilesPageOut'], 'page_id' | 'title'>

/** Files put into a space at once: how far they are, then what became of them. */
export interface Drop {
  total: number
  stored: number
  /** The page they go to, once it is known. */
  page?: LoosePage
  refused: { name: string; error: unknown }[]
  /** Those not sent any more after „Anhalten“. */
  unsent: string[]
  /** There are more than the person may upload in a minute: the rest waits its turn. */
  slowed: boolean
  /** „Anhalten“ was pressed. */
  stopping: boolean
  running: boolean
  /** Nothing was sent: the page for loose files could not be had. */
  error: unknown
  /** The file under way still arrives, the rest is not sent. */
  stop: AbortController
}

const dropKey = (spaceId: string) => ['file-drops', spaceId] as const

/** Puts files into a space. The state is kept outside the view, so the upload goes on
 *  and its outcome is told when the person comes back to the tab; it goes with
 *  everything else when somebody signs out. */
export function useDrop(spaceId: string) {
  const queryClient = useQueryClient()
  const { data: drop } = useQuery<Drop | null>({
    queryKey: dropKey(spaceId),
    queryFn: skipToken,
    staleTime: Infinity,
    gcTime: Infinity,
  })
  return {
    drop,
    start: (files: readonly File[], chosen?: LoosePage) =>
      void run(queryClient, spaceId, files, chosen),
    stop: () => {
      drop?.stop.abort()
      queryClient.setQueryData<Drop>(dropKey(spaceId), (now) => now && { ...now, stopping: true })
    },
    dismiss: () => queryClient.setQueryData<Drop | null>(dropKey(spaceId), null),
  }
}

/** One file after the other, on the page chosen, else on the space's page for loose
 *  files (made now if there is none). One that is refused stops none of the others. */
async function run(
  queryClient: QueryClient,
  spaceId: string,
  files: readonly File[],
  chosen?: LoosePage,
) {
  const key = dropKey(spaceId)
  const stop = new AbortController()
  const { signal } = stop
  // Somebody else is signed in: the rest is not sent in that person's name.
  const session = whileSignedIn()
  const personGone = () => stop.abort()
  session.addEventListener('abort', personGone)
  // Closing the window would lose the files still to come: the browser asks. One
  // listener per run, as files may go into several spaces at once.
  const askFirst = (event: BeforeUnloadEvent) => event.preventDefault()
  let now: Drop = {
    total: files.length,
    stored: 0,
    page: chosen,
    refused: [],
    unsent: [],
    slowed: false,
    stopping: false,
    running: true,
    error: null,
    stop,
  }
  const tell = (next: Partial<Drop>) => {
    // Taken away (signed out): nothing more is sent or kept for whoever comes next.
    if (queryClient.getQueryData<Drop | null>(key)?.stop !== stop) return stop.abort()
    now = { ...now, stopping: signal.aborted, ...next }
    queryClient.setQueryData<Drop>(key, now)
  }
  const onWait = () => {
    tell({ slowed: true })
    void queryClient.invalidateQueries({ queryKey: filesKey }) // show those stored so far
  }
  const waiting = { signal, onWait }
  queryClient.setQueryDefaults(['file-drops'], { gcTime: Infinity })
  queryClient.setQueryData<Drop>(key, now)
  window.addEventListener('beforeunload', askFirst)
  try {
    const page = chosen ?? (await onceAdmitted(() => loosePage(spaceId), waiting))
    tell({ page })
    for (const [index, file] of files.entries()) {
      if (signal.aborted) {
        tell({ unsent: files.slice(index).map(({ name }) => name) })
        break
      }
      try {
        await uploadAttachment(page.page_id, file, waiting)
        tell({ stored: now.stored + 1 })
      } catch (error) {
        if (signal.aborted && (isLimited(error) || isPersonChanged(error))) {
          // Stopped while it waited: it was never taken, like those behind it.
          tell({ unsent: files.slice(index).map(({ name }) => name) })
          break
        }
        tell({ refused: [...now.refused, { name: file.name, error }] })
      }
    }
  } catch (error) {
    tell(signal.aborted ? { unsent: files.map(({ name }) => name) } : { error })
  } finally {
    window.removeEventListener('beforeunload', askFirst)
    session.removeEventListener('abort', personGone)
    tell({ running: false })
    void queryClient.invalidateQueries({ queryKey: ['wiki', 'attachments'] })
    void queryClient.invalidateQueries({ queryKey: filesKey })
    void invalidateTree(queryClient, spaceId)
  }
}

async function loosePage(spaceId: string): Promise<LoosePage> {
  return unwrap(
    await api.POST('/api/spaces/{space_id}/files/page', {
      params: { path: { space_id: spaceId } },
    }),
  )
}

import { hashKey, type QueryClient } from '@tanstack/react-query'
import type { Me } from '@/lib/api'
import { noteSignedIn } from '@/lib/signedIn'
import { meQuery } from './queries'

const ME = hashKey(meQuery.queryKey)

/** Tells `lib/signedIn` who is signed in, however the app learns it: a sign-in, signing
 *  out, a session that ended, the profile read again. */
export function watchSignedIn(queryClient: QueryClient): void {
  queryClient.getQueryCache().subscribe(({ query }) => {
    if (query.queryHash !== ME) return
    const me = query.state.data as Me | null | undefined
    if (me !== undefined) noteSignedIn(me?.user.id ?? null)
  })
}

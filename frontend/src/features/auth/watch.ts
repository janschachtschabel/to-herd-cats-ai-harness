import { hashKey, type QueryClient } from '@tanstack/react-query'
import type { Me } from '@/lib/api'
import { noteSignedIn, onSignedInElsewhere } from '@/lib/signedIn'
import { forgetRead, meQuery } from './queries'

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

/** The way through the sign-in page (`app/router`). */
export interface SignInDoor {
  /** Leaves whatever page stands here for the sign-in; `asking`: with its question about
   *  what is not saved. */
  leave: (asking: boolean) => Promise<void>
  /** Asks again who is signed in, and goes back to where the tab was. */
  enter: () => Promise<void>
}

/** Follows a change of the person signed in made in another tab: the page of the one before
 *  is left with everything read for it, as on signing out here, and only then the tab is
 *  the next person's. Where she chose to stay on her page at a sign-out, it is left
 *  without asking once somebody else comes, and stays as it is when she comes back. */
export function followSignIn(queryClient: QueryClient, door: SignInDoor): void {
  let under: { id: string | null; done: Promise<void> } | null = null
  let turn = 0
  const follow = async (id: string | null, back: boolean) => {
    const mine = ++turn
    // Not within the cache's own notice of who is signed in.
    await Promise.resolve()
    if (back) {
      await queryClient.fetchQuery({ ...meQuery, staleTime: 0 })
      return door.enter()
    }
    queryClient.setQueryData(meQuery.queryKey, null)
    if (id === null) {
      // Never waited for: if she stays on the page, the way to the sign-in never ends.
      void door.leave(true).then(() => {
        if (mine === turn) forgetRead(queryClient)
      })
      return
    }
    await door.leave(false)
    forgetRead(queryClient)
    queryClient.removeQueries({ queryKey: meQuery.queryKey, exact: true })
    await door.enter()
  }
  onSignedInElsewhere((id, back) => {
    if (under?.id === id) return under.done
    const before = under?.done.catch(() => undefined) ?? Promise.resolve()
    const mine = { id, done: before.then(() => follow(id, back)) }
    under = mine
    void mine.done
      .catch(() => undefined)
      .then(() => {
        if (under === mine) under = null
      })
    return mine.done
  })
}

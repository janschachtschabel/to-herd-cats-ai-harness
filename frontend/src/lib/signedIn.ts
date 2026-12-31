import { api, ApiError, refuseWrites } from './api'
import { announce, heldBy, onAnnounced } from './otherTabs'

/** Whom this tab knows as signed in; null for nobody, or as long as it is not known. */
let person: string | null = null
let stay = new AbortController()
/** The last person known, kept while nobody is signed in. */
let last: string | null = null
/** Somebody else, while the page of the one before is being left. */
let next: string | null = null
const forgets: (() => void)[] = []
const leaves: (() => void)[] = []

/** For whatever a module keeps in this tab's memory of what a person wrote: `forget` is
 *  called before anybody else is signed in here, as a sign-in does not load the page anew.
 *  The same person finds it again, also after a session that ended by itself. */
export function forgetWithPerson(forget: () => void): void {
  forgets.push(forget)
}

/** For what must not outlast the person at the screen, whoever comes next: `end` is
 *  called on signing out too. */
export function endWithPerson(end: () => void): void {
  leaves.push(end)
}

type Show = (id: string | null, back: boolean) => Promise<void>
let elsewhere: Show | null = null

/** Who shows this tab's page anew once the browser's session is no longer this person's:
 *  somebody (`id`) signed in, or she signed out (null), in another tab. `back`: it is the
 *  same person again, after her session had ended; what she wrote may still stand here. */
export function onSignedInElsewhere(show: Show | null): void {
  elsewhere = show
}

onAnnounced((id) => {
  if (id !== person) void elsewhere?.(id, id !== null && person === null && id === last)
})

/** Whether the browser's session is another person's than the one this tab last belonged
 *  to. Known without waiting, also in a tab the browser had put to sleep. */
const isAnothers = () => {
  const now = heldBy()
  const mine = person ?? last
  return now !== null && mine !== null && now !== mine
}

// Whatever a stale tab still wants to store is not stored in the next person's name.
refuseWrites(() => {
  if (!isAnothers()) return null
  if (person !== null) void elsewhere?.(heldBy() || null, false)
  return personChanged()
})

/** She signs out here: the other tabs leave her pages too. A session that ended by itself
 *  is not told: what stands unsaved in them can be stored once she is back. */
export const noteSignedOut = (): void => announce('')

/** Told by the app whenever it learns who is signed in (`features/auth/watch.ts`). */
export function noteSignedIn(id: string | null): void {
  if (id !== null && id === next) return
  next = null
  if (id === person) return
  if (id !== null) announce(id)
  if (id === null || person === null || !elsewhere) return become(id)
  // Learnt from the server while the page of the one before still stands here: that is
  // left first, then the app notes the next person anew.
  next = id
  become(null)
  void elsewhere(id, false)
}

function become(id: string | null): void {
  person = id
  stay.abort()
  stay = new AbortController()
  for (const end of leaves) end()
  if (id === null || id === last) return
  last = id
  for (const forget of forgets) forget()
}

/** Aborted once the person signed in now no longer is. Take it when work begins that
 *  goes on by itself: what is left of it must not be done in the next person's name. */
export function whileSignedIn(): AbortSignal {
  return stay.signal
}

/** Whether this tab still belongs to whoever was signed in when this was taken: true again
 *  once the same person is back after a session that ended. For work that waits for her. */
export function samePerson(): () => boolean {
  const then = last
  return () => last === then
}

/** Asks the server whose session the browser holds, as somebody may have signed in in
 *  another tab meanwhile, and ends this one's work if it is another person's. With no
 *  session left nothing changes here: the next request is refused and leads to the login. */
export async function confirmSignedIn(): Promise<void> {
  if (person === null) return
  const { data } = await api.GET('/api/auth/me')
  if (data) noteSignedIn(data.user.id)
}

const PERSON_CHANGED = 'auth.person_changed'

/** Why work begun in the name of the person before was not done. */
export function personChanged(): ApiError {
  return new ApiError(PERSON_CHANGED, 401)
}

export function isPersonChanged(error: unknown): boolean {
  return error instanceof ApiError && error.code === PERSON_CHANGED
}

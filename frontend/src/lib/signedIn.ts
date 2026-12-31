import { api, ApiError } from './api'

/** Whom this tab knows as signed in; null for nobody, or as long as it is not known. */
let person: string | null = null
let stay = new AbortController()
/** The last person known, kept while nobody is signed in. */
let last: string | null = null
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

/** Told by the app whenever it learns who is signed in (`features/auth/watch.ts`). */
export function noteSignedIn(id: string | null): void {
  if (id === person) return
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

/** Who holds this browser's session, for all its tabs: told to the others at once, and kept
 *  where a tab that slept through it can look before it stores anything. Ids only. */
const NAME = 'herd.signedIn'

const channel = typeof BroadcastChannel === 'undefined' ? null : new BroadcastChannel(NAME)

/** Tells the other tabs who is signed in now; '' for nobody. */
export function announce(id: string): void {
  try {
    localStorage.setItem(NAME, id)
  } catch {
    // Without a store the others are told all the same.
  }
  channel?.postMessage(id)
}

/** Who was announced last, here or in another tab: '' for nobody, null if not known. */
export function heldBy(): string | null {
  try {
    return localStorage.getItem(NAME)
  } catch {
    return null
  }
}

/** `heard` gets the person another tab announced, null for nobody. */
export function onAnnounced(heard: (id: string | null) => void): void {
  channel?.addEventListener('message', ({ data }: MessageEvent<unknown>) => {
    if (typeof data === 'string') heard(data || null)
  })
}

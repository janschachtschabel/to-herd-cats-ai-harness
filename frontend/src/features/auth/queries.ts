import {
  hashKey,
  queryOptions,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query'
import { api, unwrap, type Me, type Permission, type Schemas } from '@/lib/api'
import { isLogoutHeld, runBeforeLogout } from '@/lib/beforeLogout'
import { noteSignedOut } from '@/lib/signedIn'

export const meQuery = queryOptions({
  queryKey: ['auth', 'me'],
  queryFn: async (): Promise<Me | null> => {
    const result = await api.GET('/api/auth/me')
    if (result.response.status === 401) return null
    return unwrap(result)
  },
  staleTime: 60_000,
})

/** The person logged in, or null. */
export function useMe(): Me | null {
  return useQuery(meQuery).data ?? null
}

/** Whether `me` holds a system-wide right; what the UI shows depends on nothing else. */
export function hasPermission(me: Me | null | undefined, permission: Permission): boolean {
  return me?.permissions.includes(permission) ?? false
}

export function usePermission(permission: Permission): boolean {
  return hasPermission(useMe(), permission)
}

/** The answer of the password step: signed in, or the sign-in waits for the second
 *  factor (a person with TOTP; no session yet). */
export type LoginResult = { signedIn: true } | { signedIn: false; expiresAt: string }

/** Everything read for the person who leaves; who is signed in (`me`) stays the caller's. */
export function forgetRead(queryClient: QueryClient): void {
  const kept = [meQuery.queryKey, providersQuery.queryKey].map((key) => hashKey(key))
  queryClient.removeQueries({ predicate: (q) => !kept.includes(q.queryHash) })
}

function signedIn(queryClient: QueryClient, me: Me) {
  forgetRead(queryClient)
  queryClient.setQueryData(meQuery.queryKey, me)
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: { email: string; password: string }): Promise<LoginResult> => {
      const answer = unwrap(await api.POST('/api/auth/login', { body }))
      if ('expires_at' in answer) return { signedIn: false, expiresAt: answer.expires_at }
      signedIn(queryClient, answer)
      return { signedIn: true }
    },
  })
}

/** The second step: a code from the authenticator or a recovery code. */
export function useSecondFactor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['SecondFactorIn']) =>
      unwrap(await api.POST('/api/auth/login/second-factor', { body })),
    onSuccess: (me) => signedIn(queryClient, me),
  })
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    /** False: she stays signed in, as something of hers would be lost (she is told). */
    mutationFn: async () => {
      await runBeforeLogout()
      if (isLogoutHeld()) return false
      await api.POST('/api/auth/logout')
      return true
    },
    onSettled: (left) => {
      if (left === false) return
      if (left) noteSignedOut()
      queryClient.setQueryData(meQuery.queryKey, null)
      forgetRead(queryClient)
    },
  })
}

export type SignInProvider = Schemas['PublicProviderOut']

/** The providers to offer on the sign-in page (no session needed); none on failure. */
export const providersQuery = queryOptions({
  queryKey: ['auth', 'providers'],
  queryFn: async (): Promise<SignInProvider[]> =>
    unwrap(await api.GET('/api/auth/providers', { params: { query: { limit: 100 } } })).items,
  staleTime: 60_000,
  retry: false,
})

export function useSignInProviders(): SignInProvider[] {
  return useQuery(providersQuery).data ?? []
}

/** Where a provider's sign-in starts: a full page load (the API redirects to it).
 *  `reauth`: the sign-in is the proof before linking a new account; the provider is
 *  asked for a fresh login and the browser comes back to the profile. */
export function signInHref(key: string, { reauth = false }: { reauth?: boolean } = {}): string {
  const start = `/api/auth/oidc/${encodeURIComponent(key)}/start`
  return reauth ? `${start}?reauth=true` : start
}

/** A use of the session and nothing else, for a person who works in the tab while the
 *  app asks the API nothing (R18-4, `lib/attention.ts`); the answer does not matter. */
export async function touchSession(): Promise<void> {
  await api.POST('/api/auth/me/touch')
}

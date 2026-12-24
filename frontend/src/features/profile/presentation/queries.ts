import { useMutation, useQueryClient } from '@tanstack/react-query'
import { meQuery } from '@/features/auth/queries'
import { peopleKeys } from '@/features/people/queries'
import { api, ApiError, unwrap, type Me, type Schemas } from '@/lib/api'
import { asPicture } from './picture'

/** `me` as the server answered, and the team's view of it read again. */
function useStored() {
  const queryClient = useQueryClient()
  return (me: Me) => {
    queryClient.setQueryData(meQuery.queryKey, me)
    void queryClient.invalidateQueries({ queryKey: peopleKeys.all })
    void queryClient.invalidateQueries({ queryKey: ['spaces'] }) // one's own goes by the name
  }
}

/** Saves name, position and introduction at the version the form was opened with. */
export function useSavePresentation() {
  const stored = useStored()
  return useMutation({
    mutationFn: async (body: Schemas['ProfileUpdateIn']) =>
      unwrap(await api.PATCH('/api/auth/me', { body })),
    onSuccess: stored,
  })
}

/** Sets the picture from a chosen file, or takes it away (`null`). A picture replaces
 *  the one before whatever else changed meanwhile, so a version conflict reads `me`
 *  again and stores once more. */
export function useChangePicture() {
  const queryClient = useQueryClient()
  const stored = useStored()
  return useMutation({
    mutationFn: async ({ file, version }: { file: File | null; version: number }) => {
      const picture = file && (await asPicture(file))
      const store = async (v: number) => {
        const params = { query: { version: v } }
        if (!picture) return unwrap(await api.DELETE('/api/auth/me/photo', { params }))
        return unwrap(
          await api.PUT('/api/auth/me/photo', {
            params,
            body: picture as unknown as string,
            bodySerializer: (body: unknown) => body as BodyInit,
            headers: { 'Content-Type': 'image/jpeg' },
          }),
        )
      }
      try {
        return await store(version)
      } catch (error) {
        if (!(error instanceof ApiError && error.isVersionConflict)) throw error
        const fresh = await queryClient.fetchQuery({ ...meQuery, staleTime: 0 })
        if (!fresh) throw error
        return await store(fresh.user.version)
      }
    },
    onSuccess: stored,
  })
}

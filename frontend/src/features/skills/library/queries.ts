import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { skillKeys } from '../queries'

export type LibraryEntry = Schemas['LibraryEntryOut']
export type LibraryEntryDetail = Schemas['LibraryEntryDetailOut']
export type LibraryAdoption = Schemas['LibraryAdoptOut']
/** The languages every shipped skill comes in. */
export type LibraryLanguage = LibraryEntryDetail['language']

/** The library against a target: a space's id, or null for the organisation. Its
 *  states change with the target's skills, so the keys live under `skills`. */
export const libraryKeys = {
  list: (spaceId: string | null) => [...skillKeys.all, 'library', spaceId ?? 'org'] as const,
  entry: (name: string, spaceId: string | null, language: LibraryLanguage) =>
    [...skillKeys.all, 'library', spaceId ?? 'org', name, language] as const,
}

export function useLibrary(spaceId: string | null, enabled = true) {
  return usePaged({
    ...pagedQuery(libraryKeys.list(spaceId), async (cursor) =>
      unwrap(
        await api.GET('/api/skill-library', {
          params: { query: { cursor, limit: 100, space_id: spaceId ?? undefined } },
        }),
      ),
    ),
    enabled,
  })
}

export function useLibraryEntry(name: string, spaceId: string | null, language: LibraryLanguage) {
  return useQuery({
    queryKey: libraryKeys.entry(name, spaceId, language),
    queryFn: async () =>
      unwrap(
        await api.GET('/api/skill-library/{name}', {
          params: { path: { name }, query: { space_id: spaceId ?? undefined, language } },
        }),
      ),
  })
}

/** Adopting and refreshing change the target's skills: every skill list, the library's
 *  states and agents' skill sets are read again. */
function useRefreshAfter() {
  const queryClient = useQueryClient()
  return () => {
    void queryClient.invalidateQueries({ queryKey: skillKeys.all })
    void queryClient.invalidateQueries({ queryKey: ['agents', 'detail'] })
  }
}

export function useAdoptSkills(spaceId: string | null) {
  const refresh = useRefreshAfter()
  return useMutation({
    mutationFn: async ({ names, language }: { names: string[]; language: LibraryLanguage }) =>
      unwrap(
        await api.POST('/api/skill-library/adopt', {
          body: { names, space_id: spaceId, language },
        }),
      ),
    onSuccess: refresh,
  })
}

export function useRefreshFromLibrary(name: string) {
  const refresh = useRefreshAfter()
  return useMutation({
    mutationFn: async ({
      skillId,
      version,
      language,
    }: {
      skillId: string
      version: number
      language: LibraryLanguage
    }) =>
      unwrap(
        await api.POST('/api/skill-library/{name}/refresh', {
          params: { path: { name } },
          body: { skill_id: skillId, version, language },
        }),
      ),
    onSettled: refresh,
  })
}

import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { api, ApiError, unwrap, type Schemas } from '@/lib/api'
import { backupKeys } from '../queries'
import { COPIES_ROOT } from './keys'

export type BackupDrive = Schemas['BackupDriveOut']
export type Copying = Schemas['CopyingOut']
export type DriveCopy = Schemas['CopyOut']

/** Under `backupKeys.all`: `backup.changed` reloads it. */
export const driveKey = [...backupKeys.all, 'drive'] as const

const WHILE_WORKING_MS = 5_000

/** Whether the worker is at something, or about to take it up. */
export function isWorking(copying: Copying | null, now = Date.now()): boolean {
  if (!copying?.connected || copying.state !== 'active') return false
  return Boolean(copying.doing || copying.fetch_name) || Date.parse(copying.next_at) <= now
}

export function useBackupDrive() {
  return useQuery({
    queryKey: driveKey,
    queryFn: async () => unwrap(await api.GET('/api/backups/drive')),
    refetchInterval: (query) =>
      isWorking(query.state.data?.copying ?? null) ? WHILE_WORKING_MS : false,
  })
}

/** Asked only once the list is opened, and again when told to. */
export function useDriveCopies(enabled: boolean) {
  return useQuery({
    queryKey: [COPIES_ROOT],
    queryFn: async () => unwrap(await api.GET('/api/backups/drive/copies')).items,
    enabled,
    retry: (count, error) => !(error instanceof ApiError) && count < 1,
    staleTime: Infinity,
    gcTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
}

const reload = (queryClient: QueryClient) => queryClient.invalidateQueries({ queryKey: driveKey })

/** `gcTime: 0` throughout: a client secret, a recovery key typed or shown leaves memory
 *  with the dialog that held it. */
function useDriveMutation<V, R>(send: (value: V) => Promise<R>) {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: send,
    onSettled: () => void reload(queryClient),
  })
}

export const useReloadDrive = () => {
  const queryClient = useQueryClient()
  return () => void reload(queryClient)
}

export const useCreateApp = () =>
  useDriveMutation(async (body: Schemas['AppIn']) =>
    unwrap(await api.POST('/api/backups/drive/app', { body })),
  )

export const useChangeAppSecret = () =>
  useDriveMutation(async (body: Schemas['AppSecretIn']) =>
    unwrap(await api.PATCH('/api/backups/drive/app', { body })),
  )

export const useRemoveApp = () =>
  useDriveMutation(async (version: number) =>
    unwrap(await api.DELETE('/api/backups/drive/app', { params: { query: { version } } })),
  )

/** Off to Google's consent, which comes back to `/admin/backup?status=…`. */
export const useConnect = () =>
  useDriveMutation(async () => {
    const { authorization_url } = unwrap(await api.POST('/api/backups/drive/connect'))
    window.location.assign(authorization_url)
  })

export const useDisconnect = () =>
  useDriveMutation(async (version: number) =>
    unwrap(await api.DELETE('/api/backups/drive/connect', { params: { query: { version } } })),
  )

export const useSetKeep = () =>
  useDriveMutation(async (body: Schemas['SettingsIn']) =>
    unwrap(await api.PUT('/api/backups/drive/settings', { body })),
  )

export const useCopyNow = () =>
  useDriveMutation(async () => unwrap(await api.POST('/api/backups/drive/copy')))

export const useFetchCopy = () =>
  useDriveMutation(async (body: Schemas['FetchIn']) =>
    unwrap(await api.POST('/api/backups/drive/fetch', { body })),
  )

export const useShowKey = () =>
  useDriveMutation(async () => unwrap(await api.POST('/api/backups/drive/key')).key)

export const useKeySaved = () =>
  useDriveMutation(async () => unwrap(await api.POST('/api/backups/drive/key/saved')))

export const useRenewKey = () =>
  useDriveMutation(async (version: number) =>
    unwrap(await api.POST('/api/backups/drive/key/new', { body: { version } })),
  )

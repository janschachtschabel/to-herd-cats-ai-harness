import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, unwrap, type Attachment, type Schemas } from '@/lib/api'
import { pagedQuery, usePaged } from '@/lib/paging'
import { onceAdmitted, type Waiting } from '@/lib/rateLimit'
import { invalidateTree } from '../queries'
import { pollingInterval } from './conversion'

export const attachmentsQuery = (pageId: string) =>
  pagedQuery(['wiki', 'attachments', pageId], async (cursor) =>
    unwrap(
      await api.GET('/api/pages/{page_id}/attachments', {
        params: { path: { page_id: pageId }, query: { cursor } },
      }),
    ),
  )

/** The page's files; asked again while one waits for its conversion, from 3 s
 *  doubling to 60 s, and not after a failed request (`pollingInterval`, RA6-5). */
export function useAttachments(pageId: string) {
  const [refetchInterval] = useState(pollingInterval)
  return usePaged({ ...attachmentsQuery(pageId), refetchInterval })
}

/** The file is the raw request body; its name travels in `?filename=`. Beyond the
 *  uploads a person has per minute the file waits for its turn (`onceAdmitted`), so many
 *  put down or pasted at once all arrive. */
export function uploadAttachment(
  pageId: string,
  file: File,
  waiting?: Waiting,
): Promise<Attachment> {
  return onceAdmitted(() => sendAttachment(pageId, file), waiting)
}

async function sendAttachment(pageId: string, file: File): Promise<Attachment> {
  return unwrap(
    await api.POST('/api/pages/{page_id}/attachments', {
      params: { path: { page_id: pageId }, query: { filename: file.name } },
      body: file as unknown as string,
      bodySerializer: (body: unknown) => body as BodyInit,
      headers: { 'Content-Type': 'application/octet-stream' },
    }),
  )
}

/** The page's files changed: its list and the space's (`files/queries.ts`). */
function filesChanged(queryClient: QueryClient, pageId: string) {
  void queryClient.invalidateQueries({ queryKey: ['wiki', 'files'] })
  return queryClient.invalidateQueries({ queryKey: attachmentsQuery(pageId).queryKey })
}

export function useUploadAttachment(pageId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => uploadAttachment(pageId, file),
    onSuccess: () => filesChanged(queryClient, pageId),
  })
}

export function useDeleteAttachment(pageId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (attachmentId: string) =>
      unwrap(
        await api.DELETE('/api/attachments/{attachment_id}', {
          params: { path: { attachment_id: attachmentId } },
        }),
      ),
    onSuccess: () => filesChanged(queryClient, pageId),
  })
}

/** A converted file's Markdown, asked by the preview's body, which is mounted only
 *  while it is open; `gcTime` 0, so nothing is kept once it closes (RA6-4). */
export function useAttachmentMarkdown(attachmentId: string) {
  return useQuery({
    queryKey: ['wiki', 'attachment-markdown', attachmentId],
    queryFn: async () =>
      unwrap(
        await api.GET('/api/attachments/{attachment_id}/markdown', {
          params: { path: { attachment_id: attachmentId } },
        }),
      ),
    gcTime: 0,
  })
}

/** „Neu umwandeln“ a failed conversion at the version the list showed; any answer
 *  reads the list again (a 409 shows the state as it is now). */
export function useRetryConversion(pageId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (attachment: Attachment) =>
      unwrap(
        await api.POST('/api/attachments/{attachment_id}/conversion', {
          params: { path: { attachment_id: attachment.id } },
          body: { version: attachment.conversion?.version ?? 0 },
        }),
      ),
    onSettled: () => queryClient.invalidateQueries({ queryKey: attachmentsQuery(pageId).queryKey }),
  })
}

/** „Als Seite anlegen“: a draft made from the converted text in `space_id`. The new
 *  page emits no page event (an import), so the target's tree is read again here and
 *  `onMade` is told (held by the hook, so it survives the form); a refusal reads the
 *  file list again (its state may have changed). */
export function useAttachmentAsPage(
  attachment: Attachment,
  onMade: (made: Schemas['AttachmentPageOut']) => void,
) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (body: Schemas['AttachmentPageIn']) =>
      unwrap(
        await api.POST('/api/attachments/{attachment_id}/page', {
          params: { path: { attachment_id: attachment.id } },
          body,
        }),
      ),
    onSuccess: (made) => {
      onMade(made)
      void invalidateTree(queryClient, made.page.space_id)
    },
    onError: () =>
      void queryClient.invalidateQueries({
        queryKey: attachmentsQuery(attachment.page_id).queryKey,
      }),
  })
}

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, unwrap, type Schemas } from '@/lib/api'
import { calendarKeys } from '../keys'

export type ImportResult = Schemas['CalendarImportResultOut']

/** Downloads are plain links (a GET needs no CSRF header): the browser streams the
 *  file and saves it under the name the server gives. */
export function calendarExportUrl(calendarId: string): string {
  return `/api/calendars/${encodeURIComponent(calendarId)}/export.ics`
}

export function eventExportUrl(eventId: string): string {
  return `/api/events/${encodeURIComponent(eventId)}.ics`
}

/** An `.ics` file into a calendar (`calendar.moderate`, plan M10 task 7b): the file is
 *  the raw request body. Afterwards every window and event may have changed. */
export function useImport(calendarId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (file: File) =>
      unwrap(
        await api.POST('/api/calendars/{calendar_id}/import', {
          params: { path: { calendar_id: calendarId } },
          body: file as unknown as string,
          bodySerializer: (body: unknown) => body as BodyInit,
          headers: { 'Content-Type': 'text/calendar' },
        }),
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: calendarKeys.windows })
      void queryClient.invalidateQueries({ queryKey: calendarKeys.events })
    },
  })
}

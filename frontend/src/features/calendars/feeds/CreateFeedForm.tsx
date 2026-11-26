import { useId } from 'react'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { useTotpStatus } from '@/features/profile/totp/queries'
import { Field, FormActions } from '@/features/shared/forms'
import { ErrorSmallPrint } from '@/features/shared/states'
import { EMPTY_FEED, feedBody, feedError, type FeedValues } from './access'
import { useCreateFeed, type CreatedFeed } from './queries'

export interface FeedChoice {
  id: string
  label: string
}

/** A new feed: one of the calendars one lists or „Meine Termine“, in full or busy
 *  times only; a person with TOTP gives a current code (as for an access token). */
export function CreateFeedForm({
  calendars,
  onCancel,
  onCreated,
}: {
  calendars: FeedChoice[]
  onCancel: () => void
  onCreated: (feed: CreatedFeed) => void
}) {
  const { t } = useTranslation()
  const create = useCreateFeed()
  const withTotp = Boolean(useTotpStatus().data?.enabled_at)
  const form = useForm<FeedValues>({ defaultValues: EMPTY_FEED })
  const id = useId()
  return (
    <form
      noValidate
      className="flex flex-col gap-4 rounded-lg border p-4"
      onSubmit={form.handleSubmit((values) =>
        create.mutate(feedBody(values), {
          onSuccess: (feed) => {
            onCreated(feed)
            create.reset() // the token stays only where `onCreated` shows it
          },
        }),
      )}
    >
      <Field label={t('calendar.feeds.calendar')} hint={t('calendar.feeds.calendarHint')}>
        {(props) => (
          <NativeSelect {...props} {...form.register('calendar_id')}>
            <option value="">{t('calendar.feeds.mine')}</option>
            {calendars.map((calendar) => (
              <option key={calendar.id} value={calendar.id}>
                {calendar.label}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
      <div className="flex flex-col gap-1">
        <label className="flex items-center gap-2 text-sm font-medium">
          <input
            type="checkbox"
            className="size-4 accent-primary"
            aria-describedby={`${id}-busy`}
            {...form.register('busy_only')}
          />
          {t('calendar.feeds.busyOnly')}
        </label>
        <p id={`${id}-busy`} className="text-xs text-muted-foreground">
          {t('calendar.feeds.busyOnlyHint')}
        </p>
      </div>
      {withTotp && (
        <Field label={t('totp.token.code')} hint={t('calendar.feeds.codeHint')}>
          {(props) => (
            <Input
              {...props}
              autoComplete="one-time-code"
              inputMode="numeric"
              className="w-40 font-mono tracking-widest"
              {...form.register('second_factor_code')}
            />
          )}
        </Field>
      )}
      {create.isError && (
        <Alert variant="destructive">
          <AlertDescription>
            <p className="font-medium text-destructive">{feedError(t, create.error)}</p>
            <ErrorSmallPrint error={create.error} />
          </AlertDescription>
        </Alert>
      )}
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('calendar.feeds.createSubmit')}
        </Button>
      </FormActions>
    </form>
  )
}

import { useForm, type UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Field, FormActions } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { CalendarFields, type SpaceChoice } from '../manage/CalendarFields'
import { createBody, newValues, type CalendarValues } from '../manage/form'
import { useSubscribe } from './queries'
import { SubscriptionError } from './SubscriptionError'

type SubscribeValues = CalendarValues & { url: string }

function subscribeBody(values: SubscribeValues): Schemas['SubscriptionCreate'] {
  return { url: values.url.trim(), ...createBody(values) }
}

const resolver = bodyResolver<SubscribeValues>(bodySchema('SubscriptionCreate'), subscribeBody)

/** A new read-only calendar of a space one moderates, filled from an `.ics` address
 *  (`https://` or `webcal://`) by the worker. The address goes this once: afterwards
 *  only its host is ever shown (it may hold a secret). */
export function SubscribeDialog({
  open,
  spaces,
  zone,
  onOpenChange,
}: {
  open: boolean
  spaces: SpaceChoice[]
  zone: string
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('calendar.subscriptions.createTitle')}</DialogTitle>
          <DialogDescription>{t('calendar.subscriptions.createDescription')}</DialogDescription>
        </DialogHeader>
        {open && spaces[0] && (
          <SubscribeForm
            spaces={spaces}
            initial={{ ...newValues(spaces[0].id, zone), url: '' }}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function SubscribeForm({
  spaces,
  initial,
  onDone,
}: {
  spaces: SpaceChoice[]
  initial: SubscribeValues
  onDone: () => void
}) {
  const { t } = useTranslation()
  const form = useForm<SubscribeValues>({ resolver, defaultValues: initial })
  const create = useSubscribe()
  const errors = form.formState.errors
  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={form.handleSubmit((values) =>
        create.mutate(
          { spaceId: values.space_id, body: subscribeBody(values) },
          { onSuccess: onDone },
        ),
      )}
    >
      <Field
        label={t('calendar.subscriptions.url')}
        hint={t('calendar.subscriptions.urlHint')}
        error={errors.url?.message}
      >
        {(props) => (
          <Input
            {...props}
            inputMode="url"
            autoComplete="off"
            spellCheck={false}
            {...form.register('url')}
          />
        )}
      </Field>
      {/* The calendar's own fields; the address is the only one this form adds. */}
      <CalendarFields form={form as unknown as UseFormReturn<CalendarValues>} spaces={spaces} />
      <SubscriptionError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('calendar.subscriptions.createSubmit')}
        </Button>
      </FormActions>
    </form>
  )
}

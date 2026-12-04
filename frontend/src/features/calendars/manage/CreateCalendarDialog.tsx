import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FormActions, SaveError } from '@/features/shared/forms'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { CalendarFields, type SpaceChoice } from './CalendarFields'
import { createBody, newValues, type CalendarValues } from './form'
import { useCalendarMutations } from './queries'

const resolver = bodyResolver<CalendarValues>(bodySchema('CalendarCreate'), createBody)

/** A new calendar in a space one moderates (at most 20 per space: 409 `calendar.limit`). */
export function CreateCalendarDialog({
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
          <DialogTitle>{t('calendar.manage.createTitle')}</DialogTitle>
          <DialogDescription>{t('calendar.manage.createDescription')}</DialogDescription>
        </DialogHeader>
        {open && spaces[0] && (
          <CreateForm
            spaces={spaces}
            initial={newValues(spaces[0].id, zone)}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function CreateForm({
  spaces,
  initial,
  onDone,
}: {
  spaces: SpaceChoice[]
  initial: CalendarValues
  onDone: () => void
}) {
  const { t } = useTranslation()
  const { create } = useCalendarMutations()
  const form = useForm<CalendarValues>({ resolver, defaultValues: initial })
  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={form.handleSubmit((values) =>
        create.mutate(
          { spaceId: values.space_id, body: createBody(values) },
          { onSuccess: onDone },
        ),
      )}
    >
      <CalendarFields form={form} spaces={spaces} />
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('calendar.manage.createSubmit')}
        </Button>
      </FormActions>
    </form>
  )
}

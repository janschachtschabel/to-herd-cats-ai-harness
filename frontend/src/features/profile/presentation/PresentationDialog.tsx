import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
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
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { meQuery } from '@/features/auth/queries'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { useDialogFocus } from '@/features/shared/dialogFocus'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow } from '@/features/shared/opened'
import type { Me, Schemas } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { useSavePresentation } from './queries'

type Values = Schemas['ProfileUpdateIn']
const schema = bodySchema('ProfileUpdateIn')

const FIELD_LABELS = {
  name: 'people.fields.name',
  position: 'people.fields.position',
  introduction: 'people.fields.introduction',
}

const valuesOf = (user: Me['user']): Values => ({
  name: user.name,
  position: user.position,
  introduction: user.introduction,
  version: user.version,
})

/** Name, position and introduction, as the team sees them. */
export function PresentationDialog({
  user,
  open,
  onOpenChange,
}: {
  user: Me['user']
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const focus = useDialogFocus()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg" {...focus}>
        <DialogHeader>
          <DialogTitle>{t('people.own.editTitle')}</DialogTitle>
          <DialogDescription>{t('people.own.whoSees')}</DialogDescription>
        </DialogHeader>
        {open && <PresentationForm user={user} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function PresentationForm({ user, onDone }: { user: Me['user']; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const save = useSavePresentation()
  const row = useOpenedRow(user, valuesOf)
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: valuesOf(user) })
  const errors = form.formState.errors
  const reload = () =>
    row.reload(
      async () => (await queryClient.fetchQuery({ ...meQuery, staleTime: 0 }))?.user,
      save.reset,
    )
  const onSubmit = form.handleSubmit((values) => {
    if (!values.name?.trim()) {
      form.setError('name', { message: t('validation.required') }, { shouldFocus: true })
      return
    }
    save.mutate(row.changes(values), { onSuccess: onDone })
  })
  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      <Field
        label={t('people.fields.name')}
        hint={t('people.own.nameHint')}
        error={errors.name?.message}
      >
        {(props) => <Input {...props} autoComplete="name" {...form.register('name')} />}
      </Field>
      <Field
        label={t('people.fields.position')}
        hint={t('people.own.positionHint')}
        error={errors.position?.message}
      >
        {(props) => (
          <Input {...props} autoComplete="organization-title" {...form.register('position')} />
        )}
      </Field>
      <Field
        label={t('people.fields.introduction')}
        hint={t('people.own.introductionHint')}
        error={errors.introduction?.message}
      >
        {(props) => <Textarea {...props} rows={6} {...form.register('introduction')} />}
      </Field>
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={save.error} onReload={() => void reload()} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={save.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import { useForm, useWatch, type UseFormReturn } from 'react-hook-form'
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
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { useOpenedRow } from '@/features/shared/opened'
import type { Schemas } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { MarkdownField } from './MarkdownField'
import { skillQuery, useCreateSkill, useUpdateSkill, type SkillDetail } from './queries'

type Values = Schemas['SkillCreate']
const schema = bodySchema('SkillCreate')

/** Create a skill (`skill` absent: in `spaceId`, or organisation-wide with null), or
 *  change one with its version (409: reload, input kept). `where` is an optional
 *  control above the fields (the administration's choice of the space). */
export function SkillFormDialog({
  open,
  skill,
  spaceId = null,
  where,
  onOpenChange,
}: {
  open: boolean
  skill?: SkillDetail
  spaceId?: string | null
  where?: ReactNode
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            {skill ? t('skills.edit.title', { name: skill.name }) : t('skills.create.title')}
          </DialogTitle>
          <DialogDescription>{t('skills.form.hint')}</DialogDescription>
        </DialogHeader>
        {open &&
          (skill ? (
            <EditForm skill={skill} onDone={() => onOpenChange(false)} />
          ) : (
            <CreateForm spaceId={spaceId} where={where} onDone={() => onOpenChange(false)} />
          ))}
      </DialogContent>
    </Dialog>
  )
}

const FIELD_LABELS = {
  name: 'skills.fields.name',
  description: 'skills.fields.description',
  content: 'skills.fields.content',
}

const fieldsOf = ({ name, description, content }: Values | SkillDetail) => ({
  name,
  description,
  content,
})

function CreateForm({
  spaceId,
  where,
  onDone,
}: {
  spaceId: string | null
  where?: ReactNode
  onDone: () => void
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const create = useCreateSkill()
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { name: '', description: '', content: '' },
  })
  const onSubmit = form.handleSubmit((values) =>
    create.mutate(
      { ...values, space_id: spaceId },
      {
        onSuccess: (created) => {
          onDone()
          void navigate({ to: '/skills/$skillId', params: { skillId: created.id } })
        },
      },
    ),
  )
  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      {where}
      <SkillFields form={form} />
      <SaveError error={create.error} />
      <Actions pending={create.isPending} submit={t('skills.create.submit')} onDone={onDone} />
    </form>
  )
}

function EditForm({ skill, onDone }: { skill: SkillDetail; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdateSkill(skill.id)
  const row = useOpenedRow(skill, fieldsOf)
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: fieldsOf(skill) })
  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...skillQuery(skill.id), staleTime: 0 }),
      update.reset,
    )
  const onSubmit = form.handleSubmit((values) =>
    update.mutate(row.changes(fieldsOf(values)), { onSuccess: onDone }),
  )
  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      <SkillFields form={form} />
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <Actions pending={update.isPending} submit={t('actions.save')} onDone={onDone} />
    </form>
  )
}

function SkillFields({ form }: { form: UseFormReturn<Values> }) {
  const { t } = useTranslation()
  const errors = form.formState.errors
  const content = useWatch({ control: form.control, name: 'content' })
  return (
    <>
      <Field
        label={t('skills.fields.name')}
        hint={t('skills.fields.nameHint')}
        error={errors.name?.message}
      >
        {(props) => <Input {...props} autoComplete="off" {...form.register('name')} />}
      </Field>
      <Field
        label={t('skills.fields.description')}
        hint={t('skills.fields.descriptionHint')}
        error={errors.description?.message}
      >
        {(props) => <Input {...props} {...form.register('description')} />}
      </Field>
      <MarkdownField
        label={t('skills.fields.content')}
        value={content}
        error={errors.content?.message}
        textarea={form.register('content')}
      />
    </>
  )
}

function Actions({
  pending,
  submit,
  onDone,
}: {
  pending: boolean
  submit: string
  onDone: () => void
}) {
  const { t } = useTranslation()
  return (
    <FormActions>
      <Button type="button" variant="outline" onClick={onDone}>
        {t('actions.cancel')}
      </Button>
      <Button type="submit" disabled={pending}>
        {submit}
      </Button>
    </FormActions>
  )
}

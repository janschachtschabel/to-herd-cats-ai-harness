import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate } from '@tanstack/react-router'
import { useMemo, useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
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
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions } from '@/features/shared/forms'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import type { Schemas, Space } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { PageParentSelect } from './PageParentSelect'
import { useCreatePage, useTree } from './queries'
import { startOf, type BuiltIn } from './templates/choice'
import { TemplateSelect } from './templates/TemplateSelect'
import { buildTree, flattenTree } from './tree'
import { WikiError } from './WikiError'

type Values = Schemas['PageCreate']
const schema = bodySchema('PageCreate')

interface Start {
  /** The space the page starts in. */
  spaceId: string
  /** The spaces to choose from; without them the page belongs to `spaceId`. */
  spaces?: Space[]
  initial?: { title?: string; parentId?: string | null }
}

/** A new page: in the space one is in, or, from elsewhere, in one of `spaces`. */
export function NewPageDialog({
  open,
  onOpenChange,
  ...start
}: Start & { open: boolean; onOpenChange: (open: boolean) => void }) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('wiki.create.title')}</DialogTitle>
          <DialogDescription>{t('wiki.create.description')}</DialogDescription>
        </DialogHeader>
        {open && <NewPageForm {...start} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function NewPageForm({
  spaceId: first,
  spaces,
  initial = {},
  onDone,
}: Start & { onDone: () => void }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const nameOf = useSpaceName()
  const [spaceId, setSpaceId] = useState(first)
  const tree = useTree(spaceId)
  const create = useCreatePage(spaceId)
  const options = useMemo(() => flattenTree(buildTree(tree.data ?? [])), [tree.data])
  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { title: initial.title ?? '', parent_id: initial.parentId ?? null },
  })
  const errors = form.formState.errors
  const [template, setTemplate] = useState('')

  const textOf = (name: BuiltIn) => t(`wiki.template.${name}.text`)

  const onSubmit = form.handleSubmit(({ title, parent_id }) =>
    create.mutate(
      { title, parent_id, ...startOf(template, textOf) },
      {
        onSuccess: (page) => {
          onDone()
          void navigate({
            to: '/spaces/$spaceId/p/$',
            params: { spaceId, _splat: page.path },
            search: { view: 'live' },
          })
        },
      },
    ),
  )

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      className="flex flex-col gap-4"
      aria-label={t('wiki.create.title')}
    >
      <Field label={t('wiki.fields.title')} error={errors.title?.message}>
        {(props) => <Input {...props} autoFocus {...form.register('title')} />}
      </Field>
      {spaces && (
        <Field label={t('wiki.fields.space')}>
          {(props) => (
            <NativeSelect
              {...props}
              value={spaceId}
              onChange={(event) => {
                setSpaceId(event.target.value)
                form.setValue('parent_id', null) // a page of the space before
                setTemplate('')
              }}
            >
              {spaces.map((space) => (
                <option key={space.id} value={space.id}>
                  {nameOf(space)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      <Field label={t('wiki.fields.parent')}>
        {(props) => (
          <Controller
            control={form.control}
            name="parent_id"
            render={({ field }) => (
              <PageParentSelect
                {...props}
                options={options}
                value={field.value ?? null}
                onChange={field.onChange}
              />
            )}
          />
        )}
      </Field>
      <Field label={t('wiki.template.field')}>
        {(props) => (
          <TemplateSelect
            {...props}
            nodes={tree.data ?? []}
            value={template}
            onChange={(event) => setTemplate(event.target.value)}
          />
        )}
      </Field>
      <WikiError error={create.error ?? tree.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('wiki.create.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

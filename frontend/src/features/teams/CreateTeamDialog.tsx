import { useNavigate } from '@tanstack/react-router'
import { useMemo, useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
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
import { ChosenPeople } from '@/features/directory/ChosenPeople'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import { principalKey } from '@/features/directory/queries'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import type { DirectoryEntry } from '@/lib/api'
import { bodyOf, MAX_PEOPLE, type TeamValues } from './form'
import { useCreateTeam } from './queries'
import { TeamSpaceFields } from './TeamSpaceFields'

/** Makes a team: its name, its people and the space they work in, in one step. */
export function CreateTeamDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t('teams.create.title')}</DialogTitle>
          <DialogDescription>{t('teams.create.description')}</DialogDescription>
        </DialogHeader>
        {open && <CreateTeamForm onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function CreateTeamForm({ onDone }: { onDone: () => void }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const create = useCreateTeam()
  const [people, setPeople] = useState<DirectoryEntry[]>([])
  const exclude = useMemo(() => new Set(people.map(principalKey)), [people])
  const form = useForm<TeamValues>({
    defaultValues: { name: '', description: '', space: 'new', spaceId: '', role: 'editor' },
  })
  const errors = form.formState.errors
  const name = useWatch({ control: form.control, name: 'name' })
  const full = people.length >= MAX_PEOPLE

  const onSubmit = form.handleSubmit((values) => {
    const body = bodyOf(
      values,
      people.map((person) => person.id),
    )
    create.mutate(body, {
      onSuccess: ({ team }) => {
        onDone()
        void navigate({ to: '/admin/groups/$groupId', params: { groupId: team.id } })
      },
    })
  })

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
      <Field
        label={t('groups.fields.name')}
        hint={t('teams.create.nameHint')}
        error={errors.name && t('teams.create.nameRequired')}
      >
        {(props) => (
          <Input
            {...props}
            autoFocus
            maxLength={120}
            {...form.register('name', { validate: (value) => value.trim() !== '' })}
          />
        )}
      </Field>
      <Field label={t('groups.fields.description')} hint={t('teams.create.descriptionHint')}>
        {(props) => (
          <Textarea {...props} rows={2} maxLength={500} {...form.register('description')} />
        )}
      </Field>
      <div className="flex flex-col gap-2">
        <ChosenPeople
          people={people}
          label={t('teams.create.chosen')}
          removeLabel={(person) => t('groups.members.removeNamed', { name: person })}
          onRemove={(id) => setPeople((all) => all.filter((person) => person.id !== id))}
        />
        <Field
          label={t('teams.create.people')}
          hint={full ? t('teams.create.full', { count: MAX_PEOPLE }) : t('teams.create.peopleHint')}
        >
          {(props) =>
            full ? (
              <span {...props} />
            ) : (
              <DirectoryCombobox
                control={props}
                type="user"
                selected={null}
                exclude={exclude}
                onSelect={(entry) => entry && setPeople((all) => [...all, entry])}
              />
            )
          }
        </Field>
      </div>
      <TeamSpaceFields form={form} name={name.trim()} />
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('teams.create.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

import { useWatch, type UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { Field } from '@/features/shared/forms'
import { HelpRadio } from '@/features/shared/help/HelpRadio'
import { MoreFailed } from '@/features/shared/states'
import { SPACE_ROLES } from '@/features/spaces/display'
import { useSpaces } from '@/features/spaces/queries'
import { freeSpaces, SPACE_CHOICES, type TeamValues } from './form'

/** The space a new team works in: a new one, one there is, or none yet, and what the
 *  team's people may do there. */
export function TeamSpaceFields({ form, name }: { form: UseFormReturn<TeamValues>; name: string }) {
  const { t } = useTranslation()
  const choice = useWatch({ control: form.control, name: 'space' })
  const role = useWatch({ control: form.control, name: 'role' })
  return (
    <fieldset className="flex flex-col gap-3 rounded-lg border p-3">
      <legend className="px-1 text-sm font-medium">{t('teams.space.title')}</legend>
      {SPACE_CHOICES.map((value) => (
        <HelpRadio
          key={value}
          value={value}
          {...form.register('space')}
          label={
            value === 'new' && name
              ? t('teams.space.newNamed', { name })
              : t(`teams.space.${value}`)
          }
          help={t(`teams.space.${value}Help`)}
        />
      ))}
      {choice === 'existing' && <ExistingSpace form={form} />}
      {choice !== 'none' && (
        <Field
          label={t('teams.space.role')}
          hint={`${t(`teams.roles.${role}`)} ${t('teams.space.roleHint')}`}
        >
          {(props) => (
            <NativeSelect {...props} {...form.register('role')}>
              {SPACE_ROLES.map((role) => (
                <option key={role} value={role}>
                  {t(`roles.${role}`)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
    </fieldset>
  )
}

function ExistingSpace({ form }: { form: UseFormReturn<TeamValues> }) {
  const { t } = useTranslation()
  const spaces = useSpaces()
  const free = freeSpaces(spaces.items)
  const none = !spaces.isPending && !spaces.isError && !spaces.hasMore && free.length === 0
  return (
    <Field
      label={t('teams.space.which')}
      hint={none ? t('teams.space.noneFree') : t('teams.space.whichHint')}
      error={form.formState.errors.spaceId && t('teams.space.whichRequired')}
    >
      {(props) => (
        <div className="flex flex-col gap-1.5">
          <NativeSelect
            {...props}
            {...form.register('spaceId', {
              validate: (id) => free.some((space) => space.id === id),
            })}
          >
            <option value="">{t('groups.members.choose')}</option>
            {free.map((space) => (
              <option key={space.id} value={space.id}>
                {space.name}
              </option>
            ))}
          </NativeSelect>
          <MoreFailed error={spaces.loadingMore ? null : (spaces.error ?? spaces.moreError)} />
          {spaces.hasMore && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="self-start"
              disabled={spaces.loadingMore}
              onClick={spaces.loadMore}
            >
              {t('nav.moreSpaces')}
            </Button>
          )}
        </div>
      )}
    </Field>
  )
}

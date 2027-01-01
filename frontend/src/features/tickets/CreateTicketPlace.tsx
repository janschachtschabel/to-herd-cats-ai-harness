import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import { Field } from '@/features/shared/forms'
import type { DirectoryEntry, Me, Space } from '@/lib/api'
import { ticketAbilities } from './abilities'
import type { Place, usePlace } from './newTicketPlace'
import { SprintOption } from './sprints/SprintOption'

const NONE = new Set<string>()

/** Assignee, sprint and parent of a new ticket. Anyone may take it; giving it to someone
 *  else needs `ticket.assign`. Sprint and parent show only where there is one to choose. */
export function CreateTicketPlace({
  space,
  me,
  value,
  onChange,
  place,
}: {
  space: Space
  me: Me | null
  value: Place
  onChange: (next: Place) => void
  place: ReturnType<typeof usePlace>
}) {
  const { t } = useTranslation()
  const mine: DirectoryEntry | null = me && { type: 'user', id: me.user.id, name: me.user.name }
  const taken = value.assignee?.id === mine?.id
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      <Field label={t('tickets.fields.assignee')}>
        {(props) =>
          ticketAbilities(space.my_role).assign ? (
            <div className="flex flex-col items-start gap-1 [&>:first-child]:w-full">
              <DirectoryCombobox
                control={props}
                selected={value.assignee}
                exclude={NONE}
                spaceId={space.id}
                onSelect={(assignee) => onChange({ ...value, assignee })}
              />
              {mine && !taken && (
                <Button
                  type="button"
                  size="xs"
                  variant="ghost"
                  onClick={() => onChange({ ...value, assignee: mine })}
                >
                  {t('tickets.assign.toMe')}
                </Button>
              )}
            </div>
          ) : (
            <NativeSelect
              {...props}
              value={value.assignee ? 'me' : ''}
              onChange={(e) => onChange({ ...value, assignee: e.target.value ? mine : null })}
            >
              <option value="">{t('tickets.fields.unassigned')}</option>
              <option value="me">{t('tickets.fields.me')}</option>
            </NativeSelect>
          )
        }
      </Field>
      {place.sprints.length > 0 && (
        <Field label={t('tickets.fields.sprint')}>
          {(props) => (
            <NativeSelect
              {...props}
              value={place.body.sprint_id ?? ''}
              onChange={(e) => onChange({ ...value, sprintId: e.target.value || null })}
            >
              <option value="">{t('tickets.fields.noSprint')}</option>
              {place.sprints.map((sprint) => (
                <SprintOption key={sprint.id} sprint={sprint} />
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      {place.parents.length > 0 && (
        <Field label={t('tickets.fields.parent')}>
          {(props) => (
            <NativeSelect
              {...props}
              value={place.body.parent_id ?? ''}
              onChange={(e) => onChange({ ...value, parentId: e.target.value || null })}
            >
              <option value="">{t('tickets.fields.noParent')}</option>
              {place.parents.map((parent) => (
                <option key={parent.id} value={parent.id}>
                  {`${parent.key} ${parent.title}`}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
    </div>
  )
}

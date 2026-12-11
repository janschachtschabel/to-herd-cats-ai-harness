import { X } from 'lucide-react'
import { useId, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import * as z from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { NativeSelect } from '@/components/ui/native-select'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import { Field } from '@/features/shared/forms'
import { draftKey, draftOfEntry, type AttendeeRole, type Draft } from './draft'

const email = z.email()

/** The list of attendees being edited: people and agents from the directory (only
 *  with `directory.read`; agents only for `ai.use`, which the directory decides),
 *  addresses typed in, each with its role, each removable. */
export function AttendeeEditor({
  value,
  onChange,
  canSearch,
  onTyping,
}: {
  value: Draft[]
  onChange: (next: Draft[]) => void
  canSearch: boolean
  /** Whether an address is typed but not added yet (saving would drop it). */
  onTyping?: (typing: boolean) => void
}) {
  const { t } = useTranslation()
  const listId = useId()
  const present = useMemo(() => new Set(value.map(draftKey)), [value])
  const [address, setAddress] = useState('')
  const [name, setName] = useState('')
  const [problem, setProblem] = useState<string | null>(null)

  const add = (draft: Draft) => onChange([...value, draft])
  const addAddress = () => {
    const typed = address.trim()
    if (!email.safeParse(typed).success) return setProblem(t('calendar.attendees.emailInvalid'))
    const draft: Draft = {
      type: 'email',
      id: null,
      email: typed,
      name: name.trim(),
      role: 'required',
    }
    if (present.has(draftKey(draft))) return setProblem(t('calendar.attendees.duplicate'))
    add(draft)
    setAddress('')
    onTyping?.(false)
    setName('')
    setProblem(null)
  }
  const setRole = (key: string, role: AttendeeRole) =>
    onChange(value.map((d) => (draftKey(d) === key ? { ...d, role } : d)))

  return (
    <div className="flex flex-col gap-3">
      {value.length > 0 && (
        <ul
          id={listId}
          aria-label={t('calendar.attendees.title')}
          className="flex flex-col gap-1.5"
        >
          {value.map((draft) => {
            const key = draftKey(draft)
            const label = draft.name || draft.email || ''
            return (
              <li key={key} className="flex items-center gap-2 text-sm">
                <span className="min-w-0 flex-1 truncate">
                  {label}
                  {draft.type === 'email' && draft.name && (
                    <span className="text-muted-foreground"> · {draft.email}</span>
                  )}
                  <span className="sr-only"> ({t(`calendar.attendees.kinds.${draft.type}`)})</span>
                </span>
                {/* The select's wrapper is full width: held to a fixed width, the name keeps
                    the rest of the row. */}
                <div className="w-36 shrink-0">
                  <NativeSelect
                    aria-label={t('calendar.attendees.role', { name: label })}
                    value={draft.role}
                    onChange={(event) => setRole(key, event.target.value as AttendeeRole)}
                  >
                    <option value="required">{t('calendar.attendees.roles.required')}</option>
                    <option value="optional">{t('calendar.attendees.roles.optional')}</option>
                  </NativeSelect>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  aria-label={t('calendar.attendees.remove', { name: label })}
                  onClick={() => onChange(value.filter((d) => draftKey(d) !== key))}
                >
                  <X aria-hidden />
                </Button>
              </li>
            )
          })}
        </ul>
      )}
      {canSearch && (
        <Field label={t('calendar.attendees.search')}>
          {(props) => (
            <DirectoryCombobox
              control={props}
              selected={null}
              exclude={present}
              accept={(entry) => entry.type !== 'group'}
              onSelect={(entry) => entry && add(draftOfEntry(entry))}
            />
          )}
        </Field>
      )}
      <div className="grid gap-2 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`${listId}-email`}>{t('calendar.attendees.email')}</Label>
          <Input
            id={`${listId}-email`}
            type="email"
            autoComplete="off"
            value={address}
            aria-invalid={problem ? true : undefined}
            aria-describedby={problem ? `${listId}-problem` : undefined}
            onChange={(event) => {
              setAddress(event.target.value)
              onTyping?.(event.target.value.trim() !== '')
            }}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                addAddress()
              }
            }}
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`${listId}-name`}>{t('calendar.attendees.name')}</Label>
          <Input
            id={`${listId}-name`}
            autoComplete="off"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </div>
        <Button type="button" variant="outline" onClick={addAddress}>
          {t('calendar.attendees.addEmail')}
        </Button>
      </div>
      {problem && (
        <p id={`${listId}-problem`} role="alert" className="text-xs text-destructive">
          {problem}
        </p>
      )}
    </div>
  )
}

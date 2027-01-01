import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { X } from 'lucide-react'
import { useRef } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { spaceTagsQuery } from '@/features/wiki/tags/queries'
import type { DirectoryEntry, Sprint } from '@/lib/api'
import { KINDS, type TicketKind } from '../display'
import { useEpics } from '../epics/queries'
import { SprintOption } from '../sprints/SprintOption'
import { MAX_TEXT, useTextFilter } from '../useTextFilter'
import type { BoardFilters } from './queries'
import { isNarrowed } from './search'

/** Narrows the board: by words, to one person (or nobody), one kind, one tag, one epic (and what is under it),
 *  one sprint or the backlog; and switches to the daily view (a row per person). */
export function BoardFilterBar({
  spaceId,
  filters,
  onChange,
  sprint,
  sprints,
  people,
  grouped,
  onGrouped,
}: {
  spaceId: string
  filters: BoardFilters
  onChange: (next: BoardFilters) => void
  /** The sprint shown (`undefined`: every ticket). */
  sprint: string | undefined
  sprints: Sprint[]
  people: DirectoryEntry[]
  grouped: boolean
  onGrouped: (grouped: boolean) => void
}) {
  const { t } = useTranslation()
  const tags = useQuery(spaceTagsQuery(spaceId))
  const epics = useEpics(spaceId)
  const field = useRef<HTMLInputElement>(null)
  const [text, setText] = useTextFilter(filters.q, (q) => onChange({ ...filters, q }))
  const { assignee } = filters
  const named = assignee && assignee !== 'me' && assignee !== 'none' ? assignee : undefined
  // Capped: a select is as wide as its longest option, and a title may be long.
  const label =
    'flex min-w-36 flex-1 flex-col gap-1 text-xs text-muted-foreground sm:w-38 sm:flex-none'
  return (
    <div
      className="flex flex-wrap items-end gap-3"
      role="search"
      aria-label={t('tickets.board.filters')}
    >
      <label className="flex min-w-48 flex-1 flex-col gap-1 text-xs text-muted-foreground sm:max-w-60">
        {t('tickets.board.text')}
        <Input
          ref={field}
          type="search"
          value={text}
          maxLength={MAX_TEXT}
          onChange={(e) => setText(e.target.value)}
        />
      </label>
      <label className={label}>
        {t('tickets.fields.assignee')}
        <NativeSelect
          value={assignee ?? ''}
          onChange={(e) => onChange({ ...filters, assignee: e.target.value || undefined })}
        >
          <option value="">{t('tickets.filters.any')}</option>
          <option value="me">{t('tickets.fields.me')}</option>
          <option value="none">{t('tickets.fields.unassigned')}</option>
          {named && !people.some((person) => person.id === named) && (
            <option value={named}>{t('tickets.fields.unknownPerson')}</option>
          )}
          {people.map((person) => (
            <option key={person.id} value={person.id}>
              {person.name}
            </option>
          ))}
        </NativeSelect>
      </label>
      <label className={label}>
        {t('tickets.daily.sprint')}
        <NativeSelect
          value={sprint === undefined || sprint === 'all' ? '' : sprint}
          onChange={(e) => onChange({ ...filters, sprint: e.target.value || 'all' })}
        >
          <option value="">{t('tickets.daily.allSprints')}</option>
          {sprints.map((s) => (
            <SprintOption key={s.id} sprint={s} />
          ))}
          <option value="none">{t('tickets.daily.backlog')}</option>
        </NativeSelect>
      </label>
      <label className={label}>
        {t('tickets.fields.kind')}
        <NativeSelect
          value={filters.kind ?? ''}
          onChange={(e) =>
            onChange({ ...filters, kind: (e.target.value || undefined) as TicketKind })
          }
        >
          <option value="">{t('tickets.filters.any')}</option>
          {KINDS.map((kind) => (
            <option key={kind} value={kind}>
              {t(`tickets.kinds.${kind}`)}
            </option>
          ))}
        </NativeSelect>
      </label>
      <label className={label}>
        {t('tickets.fields.tags')}
        <NativeSelect
          value={filters.tag ?? ''}
          onChange={(e) => onChange({ ...filters, tag: e.target.value || undefined })}
        >
          <option value="">{t('tickets.filters.any')}</option>
          {(tags.data ?? []).map((tag) => (
            <option key={tag.id} value={tag.id}>
              {tag.name}
            </option>
          ))}
        </NativeSelect>
      </label>
      <label className={label}>
        {t('tickets.board.epic')}
        <NativeSelect
          value={filters.epic ?? ''}
          onChange={(e) => onChange({ ...filters, epic: e.target.value || undefined })}
        >
          <option value="">{t('tickets.filters.any')}</option>
          {epics.items.map((epic) => (
            <option key={epic.id} value={epic.id}>
              {`${epic.key} ${epic.title}`}
            </option>
          ))}
        </NativeSelect>
      </label>
      <div className="flex items-end gap-3">
        <label className="flex items-center gap-2 pb-1.5 text-sm">
          <input
            type="checkbox"
            className="accent-primary"
            checked={grouped}
            onChange={(e) => onGrouped(e.target.checked)}
          />
          {t('tickets.daily.group')}
        </label>
        {isNarrowed(filters) && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              setText('') // also what was typed but did not rest yet
              onChange({})
              // The button goes with the filters: the search takes the focus.
              field.current?.focus()
            }}
          >
            <X aria-hidden />
            {t('states.resetFilters')}
          </Button>
        )}
      </div>
    </div>
  )
}

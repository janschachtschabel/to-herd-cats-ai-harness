import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useUsers } from '@/features/admin/users/queries'
import { usePermission } from '@/features/auth/queries'
import { Field } from '@/features/shared/forms'
import {
  EmptyState,
  ErrorState,
  LoadingState,
  LoadMore,
  PageHeader,
} from '@/features/shared/states'
import type { Schemas } from '@/lib/api'
import { formatDateTime } from '@/lib/format'
import { actionsByArea } from './actions'
import { detailIds, summarizeDetails, type DetailWords } from './describe'
import { useAudit, type AuditFilter } from './queries'

// Details whose values are enum members with their own translations.
const DETAIL_VALUE_KEYS: Record<string, string> = {
  role: 'roles',
  system_role: 'systemRoles',
  member_type: 'principals',
  kind: 'audit.kinds',
  ai_policy: 'ai.policy.values',
  allowed_locations: 'ai.locations',
  data_location: 'ai.locations',
  agent_write_policy: 'spaces.agentWrite.values',
  locale: 'userMenu.locales',
}

/** What an entry concerns, for who follows it up: the target's id and those in its
 *  details. */
const idLines = (entry: Schemas['AuditOut']) => [
  ...(entry.target_id ? [`${entry.target_type}: ${entry.target_id}`] : []),
  ...detailIds(entry.details),
]

/** The ids, folded: most readers never need them. */
function EntryIds({ lines }: { lines: string[] }) {
  const { t } = useTranslation()
  if (lines.length === 0) return null
  return (
    <details>
      <summary className="w-fit cursor-pointer rounded-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
        {t('audit.ids')}
      </summary>
      <ul className="font-mono break-all">
        {lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
    </details>
  )
}

export function AuditPage() {
  const { t, i18n } = useTranslation()
  const [filter, setFilter] = useState<AuditFilter>({})
  const entries = useAudit(filter)
  const people = useUsers(usePermission('user.manage'))
  const words: DetailWords = {
    key: (key) => t(`audit.detailKeys.${key}`, { defaultValue: key }),
    value: (key, value) => {
      const prefix = DETAIL_VALUE_KEYS[key]
      return prefix ? t(`${prefix}.${value}`, { defaultValue: value }) : value
    },
    flag: (on) => (on ? t('audit.values.on') : t('audit.values.off')),
    changed: t('audit.values.changed'),
  }

  return (
    <div>
      <PageHeader title={t('audit.title')} description={t('audit.description')} />
      <div className="mb-6 grid gap-3 sm:grid-cols-2">
        <Field label={t('audit.filter.actor')} hint={t('audit.filter.actorHint')}>
          {(props) => (
            <NativeSelect
              {...props}
              value={filter.actorId ?? ''}
              onChange={(e) => setFilter({ ...filter, actorId: e.target.value || undefined })}
            >
              <option value="">{t('audit.filter.anyone')}</option>
              {people.items.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
        <Field label={t('audit.filter.action')} hint={t('audit.filter.actionHint')}>
          {(props) => (
            <NativeSelect
              {...props}
              value={filter.action ?? ''}
              onChange={(e) => setFilter({ ...filter, action: e.target.value || undefined })}
            >
              <option value="">{t('audit.filter.anything')}</option>
              {actionsByArea().map((area) => (
                <optgroup key={area.key} label={t(`audit.areas.${area.key}`)}>
                  {area.actions.map((action) => (
                    <option key={action} value={action}>
                      {t(`audit.actions.${action}`)}
                    </option>
                  ))}
                </optgroup>
              ))}
            </NativeSelect>
          )}
        </Field>
      </div>
      {entries.isPending ? (
        <LoadingState />
      ) : entries.isError ? (
        <ErrorState error={entries.error} onRetry={() => void entries.refetch()} />
      ) : entries.items.length === 0 ? (
        <EmptyState text={t('audit.empty')} />
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{t('audit.fields.when')}</TableHead>
              <TableHead>{t('audit.fields.actor')}</TableHead>
              <TableHead>{t('audit.fields.action')}</TableHead>
              <TableHead>{t('audit.fields.target')}</TableHead>
              <TableHead>{t('audit.fields.details')}</TableHead>
              <TableHead>{t('audit.fields.ip')}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {entries.items.map((entry) => (
              <TableRow key={entry.id}>
                <TableCell className="whitespace-nowrap text-muted-foreground">
                  {formatDateTime(entry.created_at, i18n.language)}
                </TableCell>
                <TableCell>{entry.actor_name ?? t(`principals.${entry.actor_type}`)}</TableCell>
                <TableCell>
                  {t(`audit.actions.${entry.action}`, { defaultValue: entry.action })}
                </TableCell>
                <TableCell>
                  {t(`audit.targets.${entry.target_type}`, { defaultValue: entry.target_type })}
                </TableCell>
                <TableCell className="max-w-80 text-xs break-words whitespace-normal text-muted-foreground">
                  {summarizeDetails(entry.details, words)}
                  <EntryIds lines={idLines(entry)} />
                </TableCell>
                <TableCell className="font-mono text-xs text-muted-foreground">
                  {entry.ip ?? '–'}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      <LoadMore
        hasMore={entries.hasMore}
        loading={entries.loadingMore}
        error={entries.moreError}
        onLoad={entries.loadMore}
      />
    </div>
  )
}

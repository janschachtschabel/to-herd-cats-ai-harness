import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { isConflict, SaveError } from '@/features/shared/forms'
import { useTypedVersion } from '@/features/shared/opened'
import { copyChoices } from './copyTarget'
import { useAccountMutations } from './mutations'
import { useLinkName } from './names'
import type { Account, Link } from './queries'

/** „Ziel für Einladungen“: which two-way calendar of this account gets a copy of every
 *  event she organises or is invited to. Choosing needs `calendar.sync` (`syncing`);
 *  clearing a stored target is always offered. Her choice stays through a stale
 *  version: the account reloads and she applies it again. */
export function CopyTarget({
  account,
  links,
  syncing,
}: {
  account: Account
  links: readonly Link[]
  syncing: boolean
}) {
  const { t } = useTranslation()
  const id = useId()
  const nameOf = useLinkName()
  const { copyTarget } = useAccountMutations()
  const stored = account.copy_link_id
  const live = { value: stored, version: account.version }
  // Her choice, and the target it was made against.
  const [chosen, setChosen] = useState<{ to: string | null; opened: typeof live } | null>(null)
  const version = useTypedVersion(chosen?.opened ?? live, live, copyTarget.error)
  const value = chosen ? chosen.to : stored
  const choices = copyChoices(links, stored)
  const current = links.find((link) => link.id === stored)
  const save = (linkId: string | null) => {
    copyTarget.mutate(
      { account: { ...account, version }, linkId },
      { onSuccess: () => setChosen(null) },
    )
  }
  const conflict = isConflict(copyTarget.error)
  const label = t('calendar.accounts.copy.label')
  return (
    <div
      role="group"
      aria-labelledby={`${id}-label`}
      aria-describedby={`${id}-hint`}
      className="flex flex-col gap-2"
    >
      {syncing ? (
        <>
          <label id={`${id}-label`} htmlFor={`${id}-choice`} className="text-sm font-semibold">
            {label}
          </label>
          <div className="flex flex-wrap items-center gap-2">
            <div className="w-64">
              <NativeSelect
                id={`${id}-choice`}
                value={value ?? ''}
                disabled={copyTarget.isPending}
                onChange={(event) => {
                  copyTarget.reset()
                  setChosen({ to: event.target.value || null, opened: live })
                }}
              >
                <option value="">{t('calendar.accounts.copy.none')}</option>
                {choices.map((link) => (
                  <option key={link.id} value={link.id}>
                    {nameOf(link)}
                  </option>
                ))}
              </NativeSelect>
            </div>
            {value !== stored && (
              <Button size="sm" disabled={copyTarget.isPending} onClick={() => save(value)}>
                {t('calendar.accounts.copy.apply')}
              </Button>
            )}
          </div>
        </>
      ) : (
        <>
          <h3 id={`${id}-label`} className="text-sm font-semibold">
            {label}
          </h3>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm">
              {current ? nameOf(current) : t('calendar.accounts.copy.none')}
            </span>
            {stored && (
              <Button
                size="sm"
                variant="outline"
                disabled={copyTarget.isPending}
                onClick={() => save(null)}
              >
                {t('calendar.accounts.copy.clear')}
              </Button>
            )}
          </div>
        </>
      )}
      <p id={`${id}-hint`} className="text-xs text-muted-foreground">
        {t('calendar.accounts.copy.hint')}
      </p>
      {syncing && choices.length === 0 && (
        <p className="text-xs text-muted-foreground">{t('calendar.accounts.copy.noTwoWay')}</p>
      )}
      {conflict ? (
        <p role="status" className="text-sm">
          {t('calendar.accounts.copy.conflict')}
        </p>
      ) : (
        <SaveError error={copyTarget.error} />
      )}
    </div>
  )
}

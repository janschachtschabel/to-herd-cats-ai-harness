import type { UseQueryResult } from '@tanstack/react-query'
import { useQueryClient } from '@tanstack/react-query'
import { useId, useState, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { NativeSelect } from '@/components/ui/native-select'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { SaveError } from '@/features/shared/forms'
import { ErrorState, LoadingState } from '@/features/shared/states'
import { calendarKeys } from '../keys'
import { changeQuestion, emptiesOnChange, LINK_MODES, linkNotes } from './modes'
import { useLinkName } from './names'
import { useLinkMutations, type Link, type LinkMode } from './queries'
import { ReleaseDialog } from './ReleaseDialog'

/** An account's linked calendars, each by its calendar's name, with its mode (changed
 *  with `calendar.sync`), what its state says and „Lösen …“. */
export function LinkList({
  links,
  syncing,
  heading,
  copyLinkId,
}: {
  links: UseQueryResult<Link[]>
  syncing: boolean
  /** The account's heading: where the focus goes once a link is let go. */
  heading: RefObject<HTMLElement | null>
  /** The account's target for invitations, if any. */
  copyLinkId: string | null
}) {
  const { t } = useTranslation()
  const nameOf = useLinkName()
  const modesHint = useId()
  return (
    <div className="flex flex-col gap-2">
      <h3 className="text-sm font-semibold">{t('calendar.accounts.links')}</h3>
      {links.isPending ? (
        <LoadingState rows={1} />
      ) : links.isError ? (
        <ErrorState error={links.error} onRetry={() => void links.refetch()} />
      ) : links.data.length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('calendar.accounts.noLinks')}</p>
      ) : (
        <>
          <p id={modesHint} className="text-xs text-muted-foreground">
            {t('calendar.accounts.modesHint')}
          </p>
          <ul className="flex flex-col divide-y rounded-md border">
            {links.data.map((link) => (
              <LinkRow
                modesHint={modesHint}
                key={link.id}
                link={link}
                name={nameOf(link)}
                syncing={syncing}
                heading={heading}
                copies={link.id === copyLinkId}
              />
            ))}
          </ul>
        </>
      )}
    </div>
  )
}

function LinkRow({
  link,
  name,
  syncing,
  heading,
  copies,
  modesHint,
}: {
  modesHint: string
  link: Link
  name: string
  syncing: boolean
  heading: RefObject<HTMLElement | null>
  copies: boolean
}) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const { setMode } = useLinkMutations()
  const [asking, setAsking] = useState<LinkMode | null>(null)
  const [releasing, setReleasing] = useState(false)
  const change = (mode: LinkMode) =>
    setMode.mutate({ link, mode }, { onSuccess: () => setAsking(null) })
  const choose = (mode: LinkMode) => {
    setMode.reset()
    if (emptiesOnChange(link.mode, mode)) setAsking(mode)
    else change(mode)
  }
  const question = asking && changeQuestion(t, link.mode, asking)
  const reload = () => {
    setMode.reset()
    void queryClient.invalidateQueries({ queryKey: calendarKeys.links(link.account_id) })
  }
  return (
    <li aria-label={name} className="flex flex-col gap-2 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="min-w-0 font-medium break-words">{name}</span>
        <div className="flex flex-wrap items-center gap-2">
          {syncing ? (
            <div className="w-64">
              <NativeSelect
                aria-label={t('calendar.accounts.modeFor', { name })}
                aria-describedby={modesHint}
                value={link.mode}
                disabled={setMode.isPending}
                onChange={(event) => choose(event.target.value as LinkMode)}
              >
                {LINK_MODES.map((mode) => (
                  <option key={mode} value={mode}>
                    {t(`calendar.accounts.modes.${mode}`)}
                  </option>
                ))}
              </NativeSelect>
            </div>
          ) : (
            <span className="text-sm text-muted-foreground">
              {t(`calendar.accounts.modes.${link.mode}`)}
            </span>
          )}
          <Button size="sm" variant="outline" onClick={() => setReleasing(true)}>
            {t('calendar.accounts.unlink')}
          </Button>
        </div>
      </div>
      {linkNotes(t, link).map((note) => (
        <p key={note} className="text-sm text-muted-foreground">
          {note}
        </p>
      ))}
      {!asking && <SaveError error={setMode.error} onReload={reload} />}
      <ConfirmDialog
        open={asking !== null}
        onOpenChange={(open) => !open && setAsking(null)}
        title={question?.title ?? ''}
        text={question?.text ?? ''}
        confirmLabel={t('calendar.accounts.switchMode')}
        pending={setMode.isPending}
        error={setMode.error}
        errorView={<SaveError error={setMode.error} onReload={reload} />}
        onConfirm={() => asking && change(asking)}
      />
      <ReleaseDialog
        target={{ kind: 'link', id: link.id, name, copies }}
        open={releasing}
        onOpenChange={setReleasing}
        fallback={heading}
      />
    </li>
  )
}

import type { TFunction } from 'i18next'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from '@tanstack/react-router'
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
import { Field, SaveError } from '@/features/shared/forms'
import { LoadingState } from '@/features/shared/states'
import type { DriveAbilities } from '../abilities'
import { useAttach } from '../mutations'
import type { DriveItem, DriveLink } from '../queries'
import { AccountBrowser } from '../pick/AccountBrowser'
import { FolderBrowser } from '../pick/FolderBrowser'
import type { DriveTarget } from '../target'
import { fileIdOf } from './fileId'
import { useSources, type Source } from './sources'

/** „Datei anhängen“: a file or folder chosen through one of her connections (browsed
 *  or searched, or its address pasted), through the space's connection with
 *  `drive.moderate`, or from a folder linked in this space through the space's
 *  connection (an editor's way to the space's files: the server checks it lies
 *  below). Locking it for AI is anyone's choice here (it only tightens). */
export function AttachDialog({
  target,
  abilities,
  folders,
  open,
  onOpenChange,
}: {
  target: DriveTarget
  abilities: DriveAbilities
  folders: DriveLink[]
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>{t('drive.attach.title')}</DialogTitle>
          <DialogDescription>{t('drive.attach.description')}</DialogDescription>
        </DialogHeader>
        {open && (
          <AttachForm
            target={target}
            abilities={abilities}
            folders={folders}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function AttachForm({
  target,
  abilities,
  folders,
  onDone,
}: {
  target: DriveTarget
  abilities: DriveAbilities
  folders: DriveLink[]
  onDone: () => void
}) {
  const { t } = useTranslation()
  const sources = useSources(target, abilities, folders)
  const attach = useAttach(target)
  const [chosen, setChosen] = useState<string | null>(null)
  const [noAi, setNoAi] = useState(false)
  if (sources.isPending) return <LoadingState rows={2} />
  const source = sources.items.find((s) => s.key === chosen) ?? sources.items[0]
  if (!source) {
    return (
      <p className="text-sm text-muted-foreground">
        {t('drive.attach.noSource')}{' '}
        <Link to="/profile" className="underline">
          {t('drive.attach.toProfile')}
        </Link>
      </p>
    )
  }
  const take = (fileId: string) =>
    attach.mutate(
      { account_id: source.accountId, file_id: fileId, no_ai: noAi },
      { onSuccess: onDone },
    )
  const offer = (item: DriveItem) => (
    <Button size="sm" variant="outline" disabled={attach.isPending} onClick={() => take(item.id)}>
      {t('drive.attach.take')}
    </Button>
  )
  return (
    <div className="flex flex-col gap-4">
      <Field label={t('drive.attach.source')}>
        {(props) => (
          <NativeSelect
            {...props}
            value={source.key}
            onChange={(event) => {
              attach.reset()
              setChosen(event.target.value)
            }}
          >
            {sources.items.map((s) => (
              <option key={s.key} value={s.key}>
                {sourceName(t, s)}
              </option>
            ))}
          </NativeSelect>
        )}
      </Field>
      <label className="flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          className="mt-0.5 size-4 accent-primary"
          checked={noAi}
          onChange={(event) => setNoAi(event.target.checked)}
        />
        <span>
          <span className="font-medium">{t('drive.attach.noAi')}</span>
          <span className="block text-xs text-muted-foreground">{t('drive.attach.noAiHint')}</span>
        </span>
      </label>
      <SaveError error={attach.error} />
      {source.kind === 'folder' ? (
        <FolderBrowser key={source.key} link={source.link} actions={offer} />
      ) : (
        <AccountBrowser
          key={source.key}
          accountId={source.accountId}
          ownership={source.kind === 'own' ? 'person' : 'space'}
          actions={offer}
        />
      )}
      <PasteForm pending={attach.isPending} onTake={take} />
    </div>
  )
}

function sourceName(t: TFunction, source: Source): string {
  if (source.kind === 'own') return t('drive.attach.own', { label: source.label })
  if (source.kind === 'space') return t('drive.attach.space', { label: source.label })
  return t('drive.attach.folder', { title: source.link.title })
}

/** A Drive address or id pasted, attached through the chosen source. */
function PasteForm({ pending, onTake }: { pending: boolean; onTake: (fileId: string) => void }) {
  const { t } = useTranslation()
  const [text, setText] = useState('')
  const [wrong, setWrong] = useState(false)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const found = fileIdOf(text)
    setWrong(found === null)
    if (found) onTake(found)
  }
  return (
    <form className="flex flex-col gap-2 border-t pt-3" onSubmit={submit}>
      <Field
        label={t('drive.attach.paste')}
        hint={t('drive.attach.pasteHint')}
        error={wrong ? t('drive.attach.pasteWrong') : undefined}
      >
        {(props) => (
          <Input
            {...props}
            autoComplete="off"
            spellCheck={false}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
        )}
      </Field>
      <div>
        <Button type="submit" size="sm" disabled={pending || !text.trim()}>
          {t('drive.attach.pasteGo')}
        </Button>
      </div>
    </form>
  )
}

import { Pencil, Trash2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { Field, SaveError } from '@/features/shared/forms'
import { bodySchema } from '@/lib/schemas'
import type { Conversation } from '@/lib/api'
import { useDeleteChat, useRenameChat } from './queries'

/** Rename and delete, for the open chat. */
export function ChatActions({ chat, onDeleted }: { chat: Conversation; onDeleted: () => void }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'rename' | 'delete' | null>(null)
  const remove = useDeleteChat()
  return (
    <>
      <Button
        size="icon"
        variant="ghost"
        aria-label={t('assistant.rename.action')}
        title={t('assistant.rename.action')}
        onClick={() => setOpen('rename')}
      >
        <Pencil aria-hidden />
      </Button>
      <Button
        size="icon"
        variant="ghost"
        aria-label={t('assistant.delete.action')}
        title={t('assistant.delete.action')}
        onClick={() => setOpen('delete')}
      >
        <Trash2 aria-hidden />
      </Button>
      <Dialog open={open === 'rename'} onOpenChange={(on) => setOpen(on ? 'rename' : null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t('assistant.rename.title')}</DialogTitle>
            <DialogDescription>{t('assistant.rename.text')}</DialogDescription>
          </DialogHeader>
          <RenameForm chat={chat} onDone={() => setOpen(null)} />
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={open === 'delete'}
        title={t('assistant.delete.title')}
        text={t('assistant.delete.text')}
        confirmLabel={t('assistant.delete.action')}
        destructive
        pending={remove.isPending}
        error={remove.error}
        onConfirm={() => remove.mutate(chat.id, { onSuccess: onDeleted })}
        onOpenChange={(on) => {
          setOpen(on ? 'delete' : null)
          if (!on) remove.reset()
        }}
      />
    </>
  )
}

/** The title is one value: after somebody else's change (another tab) the typed one is
 *  saved over the current version only once that was said. */
function RenameForm({ chat, onDone }: { chat: Conversation; onDone: () => void }) {
  const { t } = useTranslation()
  const rename = useRenameChat()
  const [value, setValue] = useState(chat.title ?? '')
  const [version, setVersion] = useState(chat.version)
  const body = { title: value.trim(), version }
  const problem = bodySchema('ChatRename').safeParse(body).error
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (problem) return
    rename.mutate({ id: chat.id, ...body }, { onSuccess: onDone })
  }
  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <Field label={t('assistant.rename.label')} error={problem?.issues[0]?.message}>
        {(props) => (
          <Input {...props} value={value} onChange={(event) => setValue(event.target.value)} />
        )}
      </Field>
      <SaveError
        error={rename.error}
        onReload={() => {
          setVersion(chat.version)
          rename.reset()
        }}
      />
      <DialogFooter>
        <Button type="submit" disabled={Boolean(problem) || rename.isPending}>
          {t('assistant.rename.save')}
        </Button>
      </DialogFooter>
    </form>
  )
}

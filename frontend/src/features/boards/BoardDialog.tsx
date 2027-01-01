import { zodResolver } from '@hookform/resolvers/zod'
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { ChangedMeanwhile } from '@/features/shared/ChangedMeanwhile'
import { Field, FormActions, SaveError } from '@/features/shared/forms'
import { HelpCheck } from '@/features/shared/help/HelpCheck'
import { useOpenedRow } from '@/features/shared/opened'
import { useSpaceName } from '@/features/spaces/useSpaceName'
import type { Schemas, Space } from '@/lib/api'
import { bodySchema } from '@/lib/schemas'
import { boardQuery, useBoardMutations, useCreateBoard, type Board } from './queries'

const createSchema = bodySchema('BoardCreate')
const updateSchema = bodySchema('BoardUpdate')
type SpaceRef = Pick<Space, 'id' | 'name'>
const FIELD_LABELS = { title: 'boards.form.title', no_ai: 'boards.form.noAi' }

/** What of a board its list has too. */
export type BoardRow = Pick<Board, 'id' | 'space_id' | 'title' | 'no_ai' | 'version'>

const bodyOf = ({ title, no_ai, version }: BoardRow): Schemas['BoardUpdate'] => ({
  title,
  no_ai,
  version,
})

/** A new whiteboard in one of `spaces`; with one there is nothing to choose. */
export function NewBoardDialog({
  spaces,
  open,
  onOpenChange,
  onMade,
}: {
  spaces: SpaceRef[]
  open: boolean
  onOpenChange: (open: boolean) => void
  onMade: (board: Board) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('boards.create')}</DialogTitle>
        </DialogHeader>
        {open && (
          <NewBoardForm spaces={spaces} onMade={onMade} onCancel={() => onOpenChange(false)} />
        )}
      </DialogContent>
    </Dialog>
  )
}

function NewBoardForm({
  spaces,
  onMade,
  onCancel,
}: {
  spaces: SpaceRef[]
  onMade: (board: Board) => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const nameOf = useSpaceName()
  const [spaceId, setSpaceId] = useState(spaces[0]!.id)
  const create = useCreateBoard(spaceId)
  const form = useForm<Schemas['BoardCreate']>({
    resolver: zodResolver(createSchema),
    defaultValues: { title: '' },
  })
  return (
    <form
      onSubmit={form.handleSubmit((values) => create.mutate(values, { onSuccess: onMade }))}
      noValidate
      className="flex flex-col gap-4"
    >
      <Field label={t('boards.form.title')} error={form.formState.errors.title?.message}>
        {(props) => <Input {...props} autoFocus {...form.register('title')} />}
      </Field>
      {spaces.length > 1 && (
        <Field label={t('boards.form.space')}>
          {(props) => (
            <NativeSelect {...props} value={spaceId} onChange={(e) => setSpaceId(e.target.value)}>
              {spaces.map((space) => (
                <option key={space.id} value={space.id}>
                  {nameOf(space)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      )}
      <SaveError error={create.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={create.isPending}>
          {t('boards.form.create')}
        </Button>
      </FormActions>
    </form>
  )
}

/** A board's title, and for moderators its lock for AI. */
export function EditBoardDialog({
  board,
  mayLock,
  open,
  onOpenChange,
}: {
  board: BoardRow
  mayLock: boolean
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('boards.form.edit')}</DialogTitle>
        </DialogHeader>
        {open && (
          <EditBoardForm board={board} mayLock={mayLock} onDone={() => onOpenChange(false)} />
        )}
      </DialogContent>
    </Dialog>
  )
}

function EditBoardForm({
  board,
  mayLock,
  onDone,
}: {
  board: BoardRow
  mayLock: boolean
  onDone: () => void
}) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const { update } = useBoardMutations(board)
  const row = useOpenedRow(board, bodyOf)
  const form = useForm<Schemas['BoardUpdate']>({
    resolver: zodResolver(updateSchema),
    defaultValues: bodyOf(board),
  })
  const reload = () =>
    row.reload(
      () => queryClient.fetchQuery({ ...boardQuery(board.id), staleTime: 0 }),
      update.reset,
    )
  return (
    <form
      onSubmit={form.handleSubmit((values) =>
        update.mutate(row.changes(values), { onSuccess: onDone }),
      )}
      noValidate
      className="flex flex-col gap-4"
    >
      <Field label={t('boards.form.title')} error={form.formState.errors.title?.message}>
        {(props) => <Input {...props} {...form.register('title')} />}
      </Field>
      {mayLock && (
        <HelpCheck
          label={t('boards.form.noAi')}
          help={t('boards.form.noAiHelp')}
          {...form.register('no_ai')}
        />
      )}
      <ChangedMeanwhile fields={row.meanwhile} labels={FIELD_LABELS} />
      <SaveError error={update.error} onReload={() => void reload()} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={update.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

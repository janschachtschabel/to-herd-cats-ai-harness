import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { NativeSelect } from '@/components/ui/native-select'
import { Field, FormActions } from '@/features/shared/forms'
import { readingOrder } from './geometry'
import type { Item } from './items'
import { useShortName } from './useNames'

/** Connects two things without dragging: with the keyboard, or across a large board. */
export function ConnectDialog({
  items,
  ends,
  lead = false,
  onClose,
  onConnect,
}: {
  items: ReadonlyMap<string, Item>
  /** What was selected as it opened. */
  ends: string[]
  /** An arrow there is led elsewhere. */
  lead?: boolean
  onClose: () => void
  onConnect: (from: string, to: string) => void
}) {
  const { t } = useTranslation()
  const short = useShortName()
  const [from, setFrom] = useState(ends[0] ?? '')
  const [to, setTo] = useState(ends[1] ?? '')
  const order = readingOrder(items.values())
  const choice = (without: string) => (
    <>
      <option value="">{t('boards.canvas.connect.choose')}</option>
      {order.map((id) => (
        <option key={id} value={id} disabled={id === without}>
          {short(items.get(id))}
        </option>
      ))}
    </>
  )
  const ready = from !== to && items.has(from) && items.has(to)
  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t(`boards.canvas.connect.${lead ? 'leadTitle' : 'title'}`)}</DialogTitle>
          <DialogDescription>
            {t(`boards.canvas.connect.${lead ? 'leadText' : 'text'}`)}
          </DialogDescription>
        </DialogHeader>
        <form
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault()
            if (ready) onConnect(from, to)
          }}
        >
          <Field label={t('boards.canvas.connect.from')}>
            {(props) => (
              <NativeSelect {...props} value={from} onChange={(e) => setFrom(e.target.value)}>
                {choice(to)}
              </NativeSelect>
            )}
          </Field>
          <Field label={t('boards.canvas.connect.to')}>
            {(props) => (
              <NativeSelect {...props} value={to} onChange={(e) => setTo(e.target.value)}>
                {choice(from)}
              </NativeSelect>
            )}
          </Field>
          <FormActions>
            <Button type="button" variant="outline" onClick={onClose}>
              {t('actions.cancel')}
            </Button>
            <Button type="submit" disabled={!ready}>
              {t(lead ? 'actions.save' : 'boards.canvas.tools.connect')}
            </Button>
          </FormActions>
        </form>
      </DialogContent>
    </Dialog>
  )
}

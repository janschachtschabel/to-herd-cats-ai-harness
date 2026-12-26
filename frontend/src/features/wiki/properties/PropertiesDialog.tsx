import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'
import { Field, FormActions } from '@/features/shared/forms'
import { useTypedVersion } from '@/features/shared/opened'
import type { WikiPage } from '@/lib/api'
import { WikiError } from '../WikiError'
import { useSetProperties } from './queries'

/** The page's further properties as the YAML they are kept in. */
export function PropertiesDialog({
  page,
  open,
  onOpenChange,
}: {
  page: WikiPage
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>{t('wiki.properties.title')}</DialogTitle>
          <DialogDescription>{t('wiki.properties.description')}</DialogDescription>
        </DialogHeader>
        {open && <PropertiesForm page={page} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function PropertiesForm({ page, onDone }: { page: WikiPage; onDone: () => void }) {
  const { t } = useTranslation()
  const save = useSetProperties(page)
  const [text, setText] = useState(page.properties)
  const [opened] = useState({ value: page.properties, version: page.version })
  const live = { value: page.properties, version: page.version }
  const version = useTypedVersion(opened, live, save.error)

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate({ properties: text.trimEnd(), version }, { onSuccess: onDone })
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4">
      <Field label={t('wiki.properties.label')} hint={t('wiki.properties.hint')}>
        {(props) => (
          <Textarea
            {...props}
            autoFocus
            spellCheck={false}
            rows={8}
            maxLength={20_000}
            className="font-mono"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        )}
      </Field>
      <WikiError error={save.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={save.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

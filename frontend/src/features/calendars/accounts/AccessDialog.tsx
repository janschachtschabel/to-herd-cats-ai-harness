import { useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FormActions, SaveError } from '@/features/shared/forms'
import { bodyResolver } from '@/lib/formResolver'
import { bodySchema } from '@/lib/schemas'
import { calendarKeys } from '../keys'
import { useAccountMutations } from './mutations'
import type { Account } from './queries'
import { PasswordFields, type Credentials } from './PasswordFields'

/** A CalDAV account's new app password, at the account's version. The fields start
 *  empty (nothing stored ever comes back); the password lives in this form alone. */
export function AccessDialog({
  account,
  open,
  onOpenChange,
}: {
  account: Account
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t('calendar.accounts.access.title')}</DialogTitle>
          <DialogDescription>{t('calendar.accounts.access.description')}</DialogDescription>
        </DialogHeader>
        {open && <AccessForm account={account} onDone={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  )
}

function AccessForm({ account, onDone }: { account: Account; onDone: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const { setAccess } = useAccountMutations()
  const body = (values: Credentials) => ({ ...values, version: account.version })
  const form = useForm<Credentials>({
    resolver: bodyResolver<Credentials>(bodySchema('AccessIn'), body),
    defaultValues: { username: '', password: '' },
  })
  const reload = () => {
    setAccess.reset()
    void queryClient.invalidateQueries({ queryKey: calendarKeys.accounts })
  }
  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={form.handleSubmit((values) =>
        setAccess.mutate({ id: account.id, body: body(values) }, { onSuccess: onDone }),
      )}
    >
      <PasswordFields form={form} />
      <SaveError error={setAccess.error} onReload={reload} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={setAccess.isPending}>
          {t('actions.save')}
        </Button>
      </FormActions>
    </form>
  )
}

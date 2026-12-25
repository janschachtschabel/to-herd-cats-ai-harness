import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useTotpStatus } from '@/features/profile/totp/queries'
import { Field, SaveError } from '@/features/shared/forms'
import { useWiki } from '../../WikiContext'
import { useConnect, type CreatedConnection } from './queries'

/** A new key for this space; a person with TOTP gives a current code (as for a token). */
export function ConnectForm({ onCreated }: { onCreated: (made: CreatedConnection) => void }) {
  const { t } = useTranslation()
  const { space } = useWiki()
  const connect = useConnect()
  const withTotp = Boolean(useTotpStatus().data?.enabled_at)
  const [name, setName] = useState('')
  const [code, setCode] = useState('')
  const [tried, setTried] = useState(false)
  const blank = name.trim() === ''

  function submit(event: FormEvent) {
    event.preventDefault()
    setTried(true)
    if (blank) return
    const body = {
      space_id: space.id,
      name: name.trim(),
      ...(code.trim() ? { second_factor_code: code.trim() } : {}),
    }
    connect.mutate(body, {
      onSuccess: (made) => {
        onCreated(made)
        connect.reset() // the key stays only where `onCreated` shows it
      },
    })
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-4 rounded-lg border p-4">
      <Field
        label={t('wiki.obsidian.name')}
        hint={t('wiki.obsidian.nameHint')}
        error={tried && blank ? t('validation.required') : undefined}
      >
        {(props) => (
          <Input
            {...props}
            maxLength={100}
            autoComplete="off"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        )}
      </Field>
      {withTotp && (
        <Field label={t('totp.token.code')} hint={t('wiki.obsidian.codeHint')}>
          {(props) => (
            <Input
              {...props}
              autoComplete="one-time-code"
              inputMode="numeric"
              className="w-40 font-mono tracking-widest"
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          )}
        </Field>
      )}
      <SaveError error={connect.error} />
      <div className="flex justify-end">
        <Button type="submit" disabled={connect.isPending}>
          {t('wiki.obsidian.create')}
        </Button>
      </div>
    </form>
  )
}

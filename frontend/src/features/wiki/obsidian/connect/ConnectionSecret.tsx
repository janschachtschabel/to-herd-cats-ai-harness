import { TriangleAlert } from 'lucide-react'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { CopyButton } from '@/features/tokens/CopyButton'
import type { CreatedConnection } from './queries'

/** What the plugin's settings ask for: this app's address and the key, shown this once. */
export function ConnectionSecret({
  created,
  onDone,
}: {
  created: CreatedConnection
  onDone: () => void
}) {
  const { t } = useTranslation()
  const id = useId()
  return (
    <section aria-labelledby={id} className="flex min-w-0 flex-col gap-3">
      <h3 id={id} className="font-semibold">
        {t('wiki.obsidian.secret.title')}
      </h3>
      <Alert className="border-amber-300 bg-amber-50 text-amber-950 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-100">
        <TriangleAlert aria-hidden />
        <AlertDescription className="text-current">
          {t('wiki.obsidian.secret.warning')}
        </AlertDescription>
      </Alert>
      <Line
        label={t('wiki.obsidian.secret.address')}
        copy={t('wiki.obsidian.secret.copyAddress')}
        value={window.location.origin}
      />
      <Line
        label={t('wiki.obsidian.secret.key')}
        copy={t('wiki.obsidian.secret.copyKey')}
        value={created.secret}
      />
      <p className="text-sm text-muted-foreground">{t('wiki.obsidian.steps.paste')}</p>
      <div className="flex justify-end">
        <Button type="button" onClick={onDone}>
          {t('wiki.obsidian.secret.done')}
        </Button>
      </div>
    </section>
  )
}

function Line({ label, copy, value }: { label: string; copy: string; value: string }) {
  const id = useId()
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-medium">
        {label}
      </label>
      <div className="flex flex-wrap items-center gap-2">
        <input
          id={id}
          readOnly
          value={value}
          onFocus={(event) => event.currentTarget.select()}
          className="min-w-0 flex-1 rounded-md border bg-muted px-3 py-2 font-mono text-sm"
        />
        <CopyButton text={value} label={copy} />
      </div>
    </div>
  )
}

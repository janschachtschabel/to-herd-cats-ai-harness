import { TriangleAlert } from 'lucide-react'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { CopyButton } from '@/features/tokens/CopyButton'
import { feedAddress } from './access'
import type { CreatedFeed } from './queries'

/** A new feed's access, shown this once: the address, a user name and the token as
 *  the password, each with a copy button. „Fertig“ drops the token: nothing keeps it. */
export function FeedSecret({ feed, onDone }: { feed: CreatedFeed; onDone: () => void }) {
  const { t } = useTranslation()
  const id = useId()
  return (
    <section aria-labelledby={`${id}-title`} className="flex min-w-0 flex-col gap-3">
      <h3 id={`${id}-title`} className="font-semibold">
        {t('calendar.feeds.secret.title')}
      </h3>
      <Alert className="border-amber-300 bg-amber-50 text-amber-950 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-100">
        <TriangleAlert aria-hidden />
        <AlertDescription className="text-current">
          {t('calendar.feeds.secret.warning')}
        </AlertDescription>
      </Alert>
      <Line
        label={t('calendar.feeds.secret.address')}
        copy={t('calendar.feeds.secret.copyAddress')}
        value={feedAddress(window.location.origin, feed.id)}
      />
      <Line
        label={t('calendar.feeds.secret.user')}
        copy={t('calendar.feeds.secret.copyUser')}
        value={feed.id}
        hint={t('calendar.feeds.secret.userHint')}
      />
      <Line
        label={t('calendar.feeds.secret.password')}
        copy={t('calendar.feeds.secret.copyPassword')}
        value={feed.secret}
      />
      <p className="text-sm text-muted-foreground">{t('calendar.feeds.secret.clients')}</p>
      <div className="flex justify-end">
        <Button type="button" onClick={onDone}>
          {t('calendar.feeds.secret.done')}
        </Button>
      </div>
    </section>
  )
}

function Line({
  label,
  copy,
  value,
  hint,
}: {
  label: string
  copy: string
  value: string
  hint?: string
}) {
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
          aria-describedby={hint ? `${id}-hint` : undefined}
          onFocus={(event) => event.currentTarget.select()}
          className="min-w-0 flex-1 rounded-md border bg-muted px-3 py-2 font-mono text-sm"
        />
        <CopyButton text={value} label={copy} />
      </div>
      {hint && (
        <p id={`${id}-hint`} className="text-xs text-muted-foreground">
          {hint}
        </p>
      )}
    </div>
  )
}

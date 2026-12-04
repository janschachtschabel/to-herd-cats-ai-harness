import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { formatDateTime } from '@/lib/format'
import { useNow } from '@/lib/useNow'
import type { Subscription } from './queries'
import { lastCodeText, stateOf } from './wording'

/** What a subscription shows: its host (never the address), its state, the last
 *  fetch that worked, the next one, and why the last ones failed. */
export function SubscriptionFacts({ subscription }: { subscription: Subscription }) {
  const { t, i18n } = useTranslation()
  const when = (value: string) => formatDateTime(value, i18n.language)
  const state = stateOf(subscription)
  const now = useNow(15_000)
  return (
    <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
      <Fact label={t('calendar.subscriptions.host')}>{subscription.host}</Fact>
      <Fact label={t('calendar.subscriptions.state')}>
        {state === 'paused' && subscription.paused_at
          ? t('calendar.subscriptions.states.paused', { when: when(subscription.paused_at) })
          : t(`calendar.subscriptions.states.${state}`)}
      </Fact>
      <Fact label={t('calendar.subscriptions.fetchedAt')}>
        {subscription.fetched_at
          ? when(subscription.fetched_at)
          : t('calendar.subscriptions.neverFetched')}
      </Fact>
      {state !== 'paused' && (
        <Fact label={t('calendar.subscriptions.nextFetch')}>
          {Date.parse(subscription.next_fetch_at) <= now
            ? t('calendar.subscriptions.soon')
            : when(subscription.next_fetch_at)}
        </Fact>
      )}
      {subscription.failures > 0 && (
        <Fact label={t('calendar.subscriptions.failuresLabel')}>
          {t('calendar.subscriptions.failures', { count: subscription.failures })}
        </Fact>
      )}
      {subscription.last_code && (
        <Fact label={t('calendar.subscriptions.lastError')}>
          {lastCodeText(t, subscription.last_code)}
        </Fact>
      )}
    </dl>
  )
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="break-words">{children}</dd>
    </div>
  )
}

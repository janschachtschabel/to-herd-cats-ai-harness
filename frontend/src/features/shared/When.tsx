import { useSyncExternalStore } from 'react'
import { useTranslation } from 'react-i18next'
import { formatDateTime } from '@/lib/format'
import { whenText } from '@/lib/when'

const STEP_MS = 15_000
const listeners = new Set<() => void>()
let timer: ReturnType<typeof setInterval> | undefined

/** One clock for every time on the page, running only while there is one. */
export function onClock(listener: () => void) {
  listeners.add(listener)
  timer ??= setInterval(() => listeners.forEach((tell) => tell()), STEP_MS)
  return () => {
    listeners.delete(listener)
    if (listeners.size === 0) {
      clearInterval(timer)
      timer = undefined
    }
  }
}
const step = () => Math.floor(Date.now() / STEP_MS) * STEP_MS

/** The same words inside a sentence: `t('…', { when: when(iso) })`. */
export function useWhen(): (iso: string) => string {
  const { t, i18n } = useTranslation()
  const now = useSyncExternalStore(onClock, step)
  return (iso) => whenText(iso, now, i18n.language, t)
}

/** When something happened, in words that stay right while the page is open. */
export function When({ at, className }: { at: string; className?: string }) {
  const { i18n } = useTranslation()
  const when = useWhen()
  return (
    <time dateTime={at} title={formatDateTime(at, i18n.language)} className={className}>
      {when(at)}
    </time>
  )
}

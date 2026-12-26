import { CircleAlert, CircleCheck, X } from 'lucide-react'
import { Toast } from 'radix-ui'
import { useRef, useSyncExternalStore, type FocusEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { pageStart, returnFocus } from '@/features/shared/focus'
import { currentNotices, dismiss, onNotices, type Notice } from '@/lib/notify'
import { cn } from '@/lib/utils'
import { Button } from './button'

const STAYS_MS = 5_000
const STAYS_WITH_ACTION_MS = 10_000

const staysFor = (notice: Notice) =>
  notice.tone === 'error' ? Infinity : notice.action ? STAYS_WITH_ACTION_MS : STAYS_MS

/** Where `notify()` speaks: at the bottom, over everything, the clock standing still
 *  under the pointer and the focus (F8 leads there). */
export function Toaster() {
  const { t } = useTranslation()
  const notices = useSyncExternalStore(onNotices, currentNotices)
  const before = useRef<HTMLElement | null>(null)
  if (notices.length === 0) return null
  const entered = ({ relatedTarget: from }: FocusEvent) => {
    if (from instanceof HTMLElement && !from.closest('[data-notices]')) before.current = from
  }
  const close = (id: string) => {
    // Radix puts the focus on the viewport, which goes with the last notice.
    const inside = document.activeElement?.closest('[data-notices]') != null
    dismiss(id)
    if (inside && currentNotices().length === 0) returnFocus(before.current, pageStart)
  }
  return (
    <Toast.Provider label={t('notices.one')} swipeDirection="down">
      {notices.map((notice) => (
        <NoticeBox
          key={notice.id}
          notice={notice}
          onFocus={entered}
          onClose={() => close(notice.id)}
        />
      ))}
      {/* Above a conversation's message field, which stands at the bottom. */}
      <Toast.Viewport
        label={t('notices.label')}
        data-notices
        className="pointer-events-none fixed inset-x-0 bottom-24 z-60 mx-auto flex w-full max-w-md flex-col gap-2 px-4 outline-none print:hidden"
      />
    </Toast.Provider>
  )
}

function NoticeBox({
  notice,
  onFocus,
  onClose,
}: {
  notice: Notice
  onFocus: (event: FocusEvent) => void
  onClose: () => void
}) {
  const { t } = useTranslation()
  const failed = notice.tone === 'error'
  const Icon = failed ? CircleAlert : CircleCheck
  const { action } = notice
  return (
    <Toast.Root
      type={failed ? 'foreground' : 'background'}
      duration={staysFor(notice)}
      onFocus={onFocus}
      onOpenChange={(open) => !open && onClose()}
      className="pointer-events-auto flex items-center gap-2 rounded-lg border bg-popover py-2 pr-2 pl-3 text-sm text-popover-foreground shadow-lg outline-none data-open:animate-in data-open:fade-in-0 data-open:slide-in-from-bottom-2 focus-visible:ring-2 focus-visible:ring-ring data-[swipe=move]:translate-y-(--radix-toast-swipe-move-y) motion-reduce:animate-none"
    >
      <Icon
        aria-hidden
        className={cn(
          'size-4 shrink-0',
          failed ? 'text-destructive' : 'text-emerald-600 dark:text-emerald-400',
        )}
      />
      <Toast.Description className="min-w-0 flex-1 break-words">{notice.text}</Toast.Description>
      {action && (
        <Toast.Action asChild altText={action.label} onClick={action.run}>
          <Button variant="outline" size="sm">
            {action.label}
          </Button>
        </Toast.Action>
      )}
      <Toast.Close asChild>
        <Button variant="ghost" size="icon-sm" aria-label={t('notices.close')}>
          <X aria-hidden />
        </Button>
      </Toast.Close>
    </Toast.Root>
  )
}

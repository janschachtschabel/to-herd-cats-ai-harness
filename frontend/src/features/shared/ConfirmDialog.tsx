import { useRef, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { pageStart, returnFocus, usePageFocus } from './focus'
import { SaveError } from './forms'

/** Asks before a consequential step; stays open and shows the error if the step fails. */
export function ConfirmDialog({
  open,
  title,
  text,
  confirmLabel,
  destructive = false,
  pending,
  error,
  errorView,
  children,
  onConfirm,
  onOpenChange,
}: {
  open: boolean
  title: string
  text: string
  confirmLabel: string
  destructive?: boolean
  pending: boolean
  error: unknown
  /** Shown instead of the standard error box (e.g. a feature's own conflict text). */
  errorView?: ReactNode
  /** A choice that belongs to the question. */
  children?: ReactNode
  onConfirm: () => void
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const opener = useRef<HTMLElement | null>(null)
  const page = usePageFocus()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        // A question to answer before going on, and announced as one.
        role="alertdialog"
        onOpenAutoFocus={() => {
          const at = document.activeElement
          opener.current = at instanceof HTMLElement && at !== document.body ? at : null
        }}
        // Back to what opened it, or the page's heading where a deletion took that
        // away (review G4-2, WCAG 2.4.3); never left on <body>.
        onCloseAutoFocus={(event) => {
          event.preventDefault()
          const target = opener.current
          opener.current = null
          returnFocus(target, () => pageStart(page?.current))
        }}
      >
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{text}</DialogDescription>
        </DialogHeader>
        {children}
        {errorView ?? <SaveError error={error} />}
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            {t('actions.cancel')}
          </Button>
          <Button
            variant={destructive ? 'destructive' : 'default'}
            disabled={pending}
            onClick={onConfirm}
          >
            {confirmLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

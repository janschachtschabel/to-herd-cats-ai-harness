import { SendHorizontal } from 'lucide-react'
import { useId, type ClipboardEvent, type ComponentProps, type ReactNode, type Ref } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

export const MAX_CHARS = 20_000

/** The text field of a composer: Enter sends, Shift+Enter starts a new line (the caller's
 *  `onKeyDown` first, for its picker), files pasted into it go to `onFiles`. */
export function ComposerField({
  field,
  label,
  text,
  tooLong,
  sendable,
  hint,
  action,
  onSubmit,
  onFiles,
  onKeyDown,
  ...rest
}: Omit<ComponentProps<'textarea'>, 'value' | 'onSubmit' | 'onPaste' | 'className' | 'ref'> & {
  field: Ref<HTMLTextAreaElement>
  label: string
  text: string
  tooLong: boolean
  sendable: boolean
  hint: string
  action?: ReactNode
  onSubmit: () => void
  onFiles?: (files: File[]) => void
}) {
  const { t } = useTranslation()
  const hintId = useId()
  const onPaste = (event: ClipboardEvent) => {
    const files = [...event.clipboardData.files]
    if (!onFiles || files.length === 0) return
    event.preventDefault()
    onFiles(files)
  }
  return (
    <div className="group/composer">
      <div className="flex items-end gap-2">
        {action}
        <textarea
          {...rest}
          ref={field}
          aria-label={label}
          aria-describedby={hintId}
          aria-invalid={tooLong || undefined}
          value={text}
          rows={Math.min(8, Math.max(1, text.split('\n').length))}
          placeholder={label}
          className={cn(
            'max-h-48 min-h-9 flex-1 resize-none rounded-lg border border-input bg-transparent px-3 py-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50',
            tooLong && 'border-destructive',
          )}
          onKeyDown={(event) => {
            if (event.nativeEvent.isComposing) return
            onKeyDown?.(event)
            if (event.defaultPrevented || event.key !== 'Enter' || event.shiftKey) return
            event.preventDefault()
            onSubmit()
          }}
          onPaste={onPaste}
        />
        <Button
          size="icon"
          aria-label={t('messaging.composer.send')}
          disabled={!sendable}
          onClick={onSubmit}
        >
          <SendHorizontal aria-hidden />
        </Button>
      </div>
      {/* The keys matter while one writes; read out with the field in any case. */}
      <p
        id={hintId}
        className={cn(
          'mt-1 text-xs text-muted-foreground',
          !tooLong && 'invisible group-focus-within/composer:visible',
        )}
      >
        {tooLong ? t('messaging.composer.tooLong', { count: MAX_CHARS }) : hint}
      </p>
    </div>
  )
}

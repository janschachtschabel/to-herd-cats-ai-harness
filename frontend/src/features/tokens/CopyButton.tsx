import { Check, Copy } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { copyText } from '@/lib/clipboard'

/** Copies `text` to the clipboard; says "copied" until the text changes, or that it did
 *  not work: the text stands beside the button to be copied by hand. `label` names
 *  what is copied for screen readers ("Token kopieren"). */
export function CopyButton({ text, label }: { text: string; label: string }) {
  const { t } = useTranslation()
  const [last, setLast] = useState<{ text: string; ok: boolean } | null>(null)
  const done = last?.text === text && last.ok
  const failed = last?.text === text && !last.ok
  return (
    <>
      <Button
        type="button"
        size="sm"
        variant="outline"
        aria-label={label}
        onClick={() => {
          void copyText(text).then((ok) => setLast({ text, ok }))
        }}
      >
        {done ? <Check aria-hidden /> : <Copy aria-hidden />}
        <span aria-live="polite">{done ? t('tokens.copy.done') : t('tokens.copy.label')}</span>
      </Button>
      {failed && (
        <span role="alert" className="text-xs">
          {t('states.copyFailed')}
        </span>
      )}
    </>
  )
}

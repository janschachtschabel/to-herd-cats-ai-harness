import type { Editor } from '@tiptap/react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Field, FormActions } from '@/features/shared/forms'
import { Formula } from '../../formula/Formula'
import { understood } from '../../formula/render'
import { inlineOnly, selectedFormula, setFormula } from './formulaCommands'
import { FORMULA_PARTS, withPart } from './formulaParts'

/** The formula in LaTeX, with building blocks for people who do not know it, how it will
 *  look, and whether it stands in the text or on a line of its own. */
export function FormulaForm({
  editor,
  readOnly,
  onDone,
  onCancel,
}: {
  editor: Editor
  readOnly: boolean
  onDone: () => void
  onCancel: () => void
}) {
  const { t } = useTranslation()
  const [opened] = useState(() => ({
    formula: selectedFormula(editor.state),
    inlineOnly: inlineOnly(editor),
  }))
  const [latex, setLatex] = useState(opened.formula?.latex ?? '')
  const [block, setBlock] = useState(opened.formula?.block ?? false)
  const form = useRef<HTMLFormElement>(null)
  const submitting = useRef(false)
  const [refused, setRefused] = useState<'missing' | 'invalid' | null>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const caret = useRef<number | null>(null)
  const value = latex.trim()

  // After a building block: on where one writes on.
  useEffect(() => {
    if (caret.current === null) return
    input.current?.focus()
    input.current?.setSelectionRange(caret.current, caret.current)
    caret.current = null
  }, [latex])

  function change(next: string) {
    setLatex(next)
    setRefused(null)
  }

  function add(writes: string) {
    const field = input.current!
    const next = withPart(latex, field.selectionStart, field.selectionEnd, writes)
    caret.current = next.caret
    change(next.value)
  }

  async function submit() {
    if (!value) return setRefused('missing')
    // The first time KaTeX is still on its way: a second Enter meanwhile is the same one,
    // and after "Abbrechen" nothing is inserted any more.
    if (submitting.current) return
    submitting.current = true
    const readable = await understood(value, block)
    submitting.current = false
    if (!form.current) return
    if (!readable) return setRefused('invalid')
    if (setFormula(editor, { latex: value, block })) onDone()
  }

  return (
    <form
      ref={form}
      noValidate
      className="flex min-w-0 flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault()
        void submit()
      }}
    >
      <Field
        label={t('wiki.live.insert.formula.latex')}
        hint={t('wiki.live.insert.formula.hint')}
        error={refused ? t(`wiki.live.insert.formula.${refused}`) : undefined}
      >
        {(props) => (
          <Textarea
            {...props}
            ref={input}
            rows={3}
            spellCheck={false}
            autoComplete="off"
            autoCapitalize="off"
            className="font-mono"
            value={latex}
            onChange={(event) => change(event.target.value)}
            onKeyDown={(event) => {
              if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return
              event.preventDefault()
              void submit()
            }}
          />
        )}
      </Field>
      <div
        role="group"
        aria-label={t('wiki.live.insert.formula.parts')}
        className="flex flex-wrap gap-1"
      >
        {FORMULA_PARTS.map((part) => {
          const label = t(`wiki.live.insert.formula.part.${part.id}`)
          return (
            <Button
              key={part.id}
              type="button"
              variant="outline"
              size="sm"
              aria-label={label}
              title={label}
              onClick={() => add(part.writes)}
            >
              <span aria-hidden="true">
                <Formula latex={part.shows} />
              </span>
            </Button>
          )
        })}
      </div>
      <div className="text-sm">
        <p className="mb-1.5 font-medium">{t('wiki.live.insert.formula.preview')}</p>
        <div className="min-h-16 overflow-x-auto rounded-md border p-3 text-base">
          {value ? (
            <Formula latex={value} block={block} />
          ) : (
            <span className="text-sm text-muted-foreground">
              {t('wiki.live.insert.formula.previewEmpty')}
            </span>
          )}
        </div>
      </div>
      {!opened.inlineOnly && (
        <fieldset className="flex flex-col gap-1.5 text-sm">
          <legend className="mb-1.5 font-medium">{t('wiki.live.insert.formula.place')}</legend>
          {(['inline', 'block'] as const).map((choice) => (
            <label key={choice} className="flex items-center gap-2">
              <input
                type="radio"
                name="formula-place"
                className="accent-primary"
                checked={block === (choice === 'block')}
                onChange={() => setBlock(choice === 'block')}
              />
              {t(`wiki.live.insert.formula.${choice}`)}
            </label>
          ))}
        </fieldset>
      )}
      {readOnly && (
        <p role="status" className="text-sm">
          {t('wiki.live.insert.readOnly')}
        </p>
      )}
      <FormActions>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('actions.cancel')}
        </Button>
        <Button type="submit" disabled={readOnly}>
          {t(opened.formula ? 'wiki.live.insert.formula.save' : 'wiki.live.insert.submit')}
        </Button>
      </FormActions>
    </form>
  )
}

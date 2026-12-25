import { useLayoutEffect, useRef, type ClipboardEvent } from 'react'
import { FORMULA_BLOCK } from './find'
import { showFormula } from './render'

/** A formula as people read it, in the text or centred on a line of its own. */
export function Formula({ latex, block = false }: { latex: string; block?: boolean }) {
  const ref = useRef<HTMLSpanElement>(null)
  useLayoutEffect(() => showFormula(ref.current!, latex, block), [latex, block])

  /** Selected alone, the browser would copy its signs without the formula around them. */
  function copy(event: ClipboardEvent<HTMLSpanElement>) {
    const formula = ref.current!
    const selection = window.getSelection()
    if (!selection?.rangeCount) return
    if (!formula.contains(selection.getRangeAt(0).commonAncestorContainer)) return
    event.preventDefault()
    const markdown = block ? `\`\`\`${FORMULA_BLOCK}\n${latex}\n\`\`\`` : `$\`${latex}\`$`
    event.clipboardData.setData('text/plain', markdown)
    event.clipboardData.setData('text/html', (formula.cloneNode() as Element).outerHTML)
  }

  // `data-latex` goes with a copy, so that it can be pasted as a formula
  // (`collab/insert/pastedHtml.ts`). What the span holds is drawn by `showFormula`.
  return (
    <span
      ref={ref}
      data-latex={latex}
      className={block ? 'formula formula-block' : 'formula'}
      onCopy={copy}
    />
  )
}

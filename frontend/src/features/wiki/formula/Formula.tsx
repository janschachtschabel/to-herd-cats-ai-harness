import { useLayoutEffect, useRef } from 'react'
import { showFormula } from './render'

/** A formula as people read it, in the text or centred on a line of its own. */
export function Formula({ latex, block = false }: { latex: string; block?: boolean }) {
  const ref = useRef<HTMLSpanElement>(null)
  useLayoutEffect(() => showFormula(ref.current!, latex, block), [latex, block])
  // What it holds is drawn by `showFormula`, not by React.
  return <span ref={ref} className={block ? 'formula formula-block' : 'formula'} />
}

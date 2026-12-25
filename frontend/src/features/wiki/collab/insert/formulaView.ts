// Shows the formulas of the text (`formulaCommands.ts`): their source is hidden and the
// drawn formula stands in its place, unless the caret is inside. Only decorations: the
// shared document is never changed for them, so nothing here concerns the collab process.
import { Extension } from '@tiptap/core'
import { NodeSelection, Plugin, TextSelection, type EditorState } from '@tiptap/pm/state'
import { Decoration, DecorationSet, type EditorView } from '@tiptap/pm/view'
import { pageBudget } from '../../formula/limits'
import { showFormula } from '../../formula/render'
import { formulaBeside, formulasInBlock, isFormulaBlock, selectedFormula } from './formulaCommands'

export interface FormulaViewOptions {
  /** Names the drawn formula as something to press. */
  hint: string
  /** The person pressed a formula; it is selected. */
  onOpen: () => void
}

function widget(
  view: EditorView,
  getPos: () => number | undefined,
  latex: string,
  block: boolean,
  selected: boolean,
  options: FormulaViewOptions,
) {
  const element = document.createElement('span')
  element.className = `formula formula-live${block ? ' formula-block' : ''}`
  element.classList.toggle('formula-selected', selected)
  element.contentEditable = 'false'
  element.dataset.latex = latex // for its styles
  if (view.editable) element.title = options.hint
  showFormula(element, latex, block)
  element.addEventListener('mousedown', (event) => {
    event.preventDefault()
    const pos = getPos()
    if (event.button !== 0 || pos === undefined || !view.editable) return
    const { doc, tr } = view.state
    // A formula on its own line stands before its source, one in the text behind it.
    if (block) tr.setSelection(NodeSelection.create(doc, pos))
    else {
      const $pos = doc.resolve(pos)
      const range = formulasInBlock($pos.parent).find(({ to }) => $pos.start() + to === pos)
      if (!range) return
      tr.setSelection(TextSelection.create(doc, $pos.start() + range.from, pos))
    }
    view.dispatch(tr)
    // Selected, it is drawn anew, so its own `click` never comes: wait for the button.
    window.addEventListener(
      'mouseup',
      ({ target }) => {
        const still = target instanceof Element && target.closest('.formula-live')
        if (still && view.editable && selectedFormula(view.state)) options.onOpen()
      },
      { once: true },
    )
  })
  return element
}

function decorations(state: EditorState, options: FormulaViewOptions): DecorationSet {
  const { doc, selection } = state
  const found: Decoration[] = []
  const affordable = pageBudget() // beyond it the source stays, as on the page
  function add(from: number, to: number, latex: string, block: boolean) {
    if (!affordable(latex)) return
    const { anchor, head } = selection
    const whole = selection.from <= from && to <= selection.to
    const inside = [anchor, head].some((pos) => from < pos && pos < to)
    if (!inside) {
      const hidden = { class: 'formula-source' }
      found.push(block ? Decoration.node(from, to, hidden) : Decoration.inline(from, to, hidden))
    }
    found.push(
      Decoration.widget(
        block ? from : to,
        (view, getPos) => widget(view, getPos, latex, block, whole, options),
        {
          side: -1,
          key: JSON.stringify([latex, block, whole]), // drawn anew only when that changes
          ignoreSelection: true,
          stopEvent: (event: Event) => event.type === 'mousedown',
        },
      ),
    )
  }
  doc.descendants((node, pos) => {
    if (!node.isTextblock) return
    if (isFormulaBlock(node)) add(pos, pos + node.nodeSize, node.textContent, true)
    else {
      for (const { from, to, latex } of formulasInBlock(node)) {
        add(pos + 1 + from, pos + 1 + to, latex, false)
      }
    }
    return false
  })
  return DecorationSet.create(doc, found)
}

export const FormulaView = Extension.create<FormulaViewOptions>({
  name: 'formulaView',
  priority: 1000, // its keys before the text's own
  addOptions: () => ({ hint: '', onOpen: () => {} }),
  addKeyboardShortcuts() {
    /** Selects the formula beside the caret. */
    const select = (side: -1 | 1) => () => {
      const { state, view } = this.editor
      const beside = formulaBeside(state, side)
      if (!beside) return false
      view.dispatch(state.tr.setSelection(beside).scrollIntoView())
      return true
    }
    /** Takes a formula in the text off at once; one on its own line is selected first. */
    const remove = (side: -1 | 1) => () => {
      const { state, view } = this.editor
      const beside = formulaBeside(state, side)
      if (!beside) return false
      const tr = state.tr.setSelection(beside)
      if (beside instanceof TextSelection) tr.deleteSelection()
      view.dispatch(tr.scrollIntoView())
      return true
    }
    /** From a selected formula to its left or right. */
    const leave = (side: -1 | 1) => () => {
      const { state, view } = this.editor
      const { selection } = state
      const formula = selectedFormula(state)
      if (!formula || formula.block) return false
      if (selection.from !== formula.from || selection.to !== formula.to) return false
      const pos = side < 0 ? formula.from : formula.to
      view.dispatch(state.tr.setSelection(TextSelection.create(state.doc, pos)))
      return true
    }
    return {
      ArrowLeft: () => leave(-1)() || select(-1)(),
      ArrowRight: () => leave(1)() || select(1)(),
      Backspace: remove(-1),
      Delete: remove(1),
    }
  },
  addProseMirrorPlugins() {
    const { options } = this
    return [
      new Plugin<DecorationSet>({
        state: {
          init: (_config, state) => decorations(state, options),
          apply: (tr, value, _old, state) =>
            tr.docChanged || tr.selectionSet ? decorations(state, options) : value,
        },
        props: {
          decorations(state) {
            return this.getState(state)
          },
        },
      }),
    ]
  },
})

/** The room kept between the editor's bar and the line a person writes in. */
const GAP = 8

export const roomOf = (bar: HTMLElement): number => bar.offsetHeight + GAP

/** How much of the page's top the bar (`EditorBar`) covers while it sticks there: the
 *  editor scrolls a caret below it. */
export function coveredBy(toolbarSlot: HTMLElement | null): number {
  const bar = toolbarSlot?.closest<HTMLElement>('[data-editor-bar]')
  return bar ? roomOf(bar) : 0
}

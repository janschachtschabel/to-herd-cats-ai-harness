import type { TFunction } from 'i18next'
import { errorMessage } from './errors'
import { notify } from './notify'

/** Says that something was done and offers to take it back. A refused undo is said in
 *  the same place and stays until it is closed: nothing else would show it. */
export function notifyWithUndo(
  t: TFunction,
  {
    id,
    text,
    undone,
    undo,
  }: { id: string; text: string; undone: string; undo: () => Promise<unknown> },
): void {
  notify({
    id,
    text,
    action: {
      label: t('notices.undo'),
      run: () => {
        undo().then(
          () => notify({ id, text: undone }),
          (error: unknown) => notify({ id, text: errorMessage(t, error), tone: 'error' }),
        )
      },
    },
  })
}

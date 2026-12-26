import { Slot, Tooltip as TooltipPrimitive } from 'radix-ui'
import {
  createContext,
  useContext,
  type ComponentProps,
  type FocusEvent,
  type ReactNode,
} from 'react'

const Provided = createContext(false)

/** Once around the app: after the first hint the next ones come without waiting. */
export function HintProvider({ children }: { children: ReactNode }) {
  return (
    <TooltipPrimitive.Provider delayDuration={500} skipDelayDuration={300}>
      <Provided value>{children}</Provided>
    </TooltipPrimitive.Provider>
  )
}

/** Only for the keyboard: a menu or dialog that closes gives the focus back to its
 *  button, and whoever works with the mouse did not ask for its name then. */
function onlyForTheKeyboard(event: FocusEvent<HTMLElement>) {
  if (!event.currentTarget.matches(':focus-visible')) event.preventDefault()
}

/** Hands the trigger's props on to the control, but not the description by the hint: it
 *  says nothing but the name. A description of the control's own stays. */
function Undescribed({ 'aria-describedby': _hint, ...props }: ComponentProps<typeof Slot.Root>) {
  return <Slot.Root {...props} />
}

/** What a control without words does, shown to the eye on hover and keyboard focus.
 *  `children` is the one control; its accessible name is its own affair (`aria-label`),
 *  so the hint is never read out a second time. */
export function Hint({ text, children }: { text: string; children: ReactNode }) {
  const provided = useContext(Provided)
  const hint = (
    <TooltipPrimitive.Root>
      <TooltipPrimitive.Trigger asChild onFocus={onlyForTheKeyboard}>
        <Undescribed>{children}</Undescribed>
      </TooltipPrimitive.Trigger>
      <TooltipPrimitive.Portal>
        <TooltipPrimitive.Content
          data-slot="hint"
          sideOffset={6}
          collisionPadding={8}
          aria-hidden
          className="pointer-events-none z-50 max-w-64 rounded-md bg-foreground px-2 py-1 text-xs break-words text-background shadow-md select-none print:hidden"
        >
          {text}
        </TooltipPrimitive.Content>
      </TooltipPrimitive.Portal>
    </TooltipPrimitive.Root>
  )
  return provided ? hint : <HintProvider>{hint}</HintProvider>
}

import type { LucideIcon } from 'lucide-react'
import type { ComponentProps } from 'react'
import { Button } from '@/components/ui/button'

/** One button of the editor's toolbar: an icon, named for screen readers and on hover. */
export function ToolButton({
  label,
  icon: Icon,
  pressed,
  ...props
}: Omit<ComponentProps<typeof Button>, 'children'> & {
  label: string
  icon: LucideIcon
  /** Whether it applies at the caret; undefined for a tool that is no switch. */
  pressed?: boolean
}) {
  return (
    <Button
      type="button"
      variant={pressed ? 'secondary' : 'ghost'}
      size="icon-sm"
      aria-label={label}
      title={label}
      aria-pressed={pressed}
      {...props}
    >
      <Icon aria-hidden />
    </Button>
  )
}

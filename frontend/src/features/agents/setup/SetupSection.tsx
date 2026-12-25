import { useId, type ReactNode } from 'react'

/** One part of an agent's page: a card with its heading, what it is for and, beside the
 *  heading, what can be added. `id` is where the overview's link leads. */
export function SetupSection({
  id,
  title,
  hint,
  actions,
  children,
}: {
  id: string
  title: string
  hint: ReactNode
  actions?: ReactNode
  children: ReactNode
}) {
  const heading = useId()
  return (
    <section
      id={id}
      aria-labelledby={heading}
      className="flex min-w-0 scroll-mt-4 flex-col gap-3 rounded-lg border p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id={heading} className="text-base font-semibold">
          {title}
        </h2>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </div>
      <p className="max-w-4xl text-sm text-muted-foreground">{hint}</p>
      {children}
    </section>
  )
}

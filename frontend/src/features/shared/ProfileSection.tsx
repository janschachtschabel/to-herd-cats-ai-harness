import { useId, type ReactNode } from 'react'

/** One section of the profile: every one a box of its own with the same heading, the
 *  same words below it and the same distances, whichever feature it comes from. The
 *  page lays them out in columns (`section-columns`); none is torn between two. */
export function ProfileSection({
  title,
  description,
  children,
}: {
  title: string
  description?: ReactNode
  children?: ReactNode
}) {
  const id = useId()
  return (
    <section
      aria-labelledby={id}
      className="flex min-w-0 flex-col gap-3 rounded-lg border p-4 sm:p-5"
    >
      <div>
        <h2 id={id} className="text-base font-semibold">
          {title}
        </h2>
        {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
      </div>
      {children}
    </section>
  )
}

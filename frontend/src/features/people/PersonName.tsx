import { Link } from '@tanstack/react-router'
import type { Schemas } from '@/lib/api'
import { useSeesPeople } from './queries'

/** An author's name; a person's leads to their profile for whoever may see it. */
export function PersonName({
  author,
  name,
  className,
}: {
  author: Pick<Schemas['MessageAuthorOut'], 'type' | 'id'> | null
  name: string
  className?: string
}) {
  const sees = useSeesPeople()
  if (author?.type !== 'user' || !sees) return <span className={className}>{name}</span>
  return (
    <Link
      to="/team/$personId"
      params={{ personId: author.id }}
      className={`${className ?? ''} underline-offset-4 hover:underline`}
    >
      {name}
    </Link>
  )
}

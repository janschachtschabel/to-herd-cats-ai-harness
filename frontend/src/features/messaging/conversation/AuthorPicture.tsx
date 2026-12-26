import { Bot, Mail } from 'lucide-react'
import { PersonAvatar } from '@/features/people/PersonAvatar'
import type { Schemas } from '@/lib/api'

const SIZE = 'mt-0.5 size-8 shrink-0'

/** Who speaks, at a glance, beside a message: a person's picture or initials, a sign
 *  for an agent and for a mail taken in. Decoration: the name stands beside it. */
export function AuthorPicture({
  author,
  name,
}: {
  author: Pick<Schemas['MessageAuthorOut'], 'type' | 'id' | 'photo_tag'> | null
  name: string
}) {
  if (author?.type === 'user') {
    const person = { id: author.id, name, photo_tag: author.photo_tag ?? null }
    return <PersonAvatar person={person} className={`${SIZE} text-xs`} />
  }
  const Icon = author ? Bot : Mail
  return (
    <span
      aria-hidden
      className={`${SIZE} flex items-center justify-center rounded-full bg-muted text-muted-foreground`}
    >
      <Icon className="size-4" />
    </span>
  )
}

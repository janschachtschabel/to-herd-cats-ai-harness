import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { initials } from './initials'

export interface Pictured {
  id: string
  name: string
  photo_tag: string | null
}

/** A person's picture, else their initials. Decoration: the name always stands beside
 *  it. The tag in the address changes with the picture, so a new one shows at once. */
export function PersonAvatar({ person, className }: { person: Pictured; className?: string }) {
  return (
    <Avatar className={className} aria-hidden>
      {person.photo_tag && (
        <AvatarImage src={`/api/people/${person.id}/photo?tag=${person.photo_tag}`} alt="" />
      )}
      <AvatarFallback className="text-[length:inherit]">{initials(person.name)}</AvatarFallback>
    </Avatar>
  )
}

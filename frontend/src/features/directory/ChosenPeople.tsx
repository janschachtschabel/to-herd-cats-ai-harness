import { X } from 'lucide-react'
import type { DirectoryEntry } from '@/lib/api'

/** The people picked so far, each with a button that takes them out again. */
export function ChosenPeople({
  people,
  label,
  removeLabel,
  onRemove,
}: {
  people: readonly DirectoryEntry[]
  label: string
  removeLabel: (name: string) => string
  onRemove: (id: string) => void
}) {
  if (people.length === 0) return null
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label={label}>
      {people.map((person) => (
        <li
          key={person.id}
          className="inline-flex items-center gap-1 rounded-full border bg-muted px-2 py-0.5 text-sm"
        >
          {person.name}
          <button
            type="button"
            className="rounded-full p-0.5 hover:bg-background"
            aria-label={removeLabel(person.name)}
            onClick={() => onRemove(person.id)}
          >
            <X className="size-3" aria-hidden />
          </button>
        </li>
      ))}
    </ul>
  )
}

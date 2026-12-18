import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import type { DemoPerson } from './queries'

/** The demo people with their sign-in addresses and whether they may still sign in. */
export function DemoPeople({ people }: { people: DemoPerson[] }) {
  const { t } = useTranslation()
  return (
    <div className="text-sm">
      <h3 className="mb-1 font-medium">{t('backup.demo.people.title')}</h3>
      <ul className="flex flex-col gap-1">
        {people.map((person) => (
          <li key={person.id} className="flex flex-wrap items-center gap-2">
            <span>{person.name}</span>
            <code className="text-xs">{person.email}</code>
            <Badge variant={person.active ? 'secondary' : 'outline'}>
              {person.active ? t('backup.demo.people.active') : t('backup.demo.people.locked')}
            </Badge>
          </li>
        ))}
      </ul>
    </div>
  )
}

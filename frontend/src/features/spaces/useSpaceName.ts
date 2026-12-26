import { useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { useMe } from '@/features/auth/queries'
import { isOwnPersonal } from './display'
import { useSidebarSpaces } from './queries'

/** A space's name as it is shown to me: my own personal space is "Mein Bereich", whatever
 *  it is stored as. Told by its id, as some answers name a space by id and name alone; my
 *  own space comes first in the list, so its first page holds it. */
export function useSpaceName() {
  const { t } = useTranslation()
  const me = useMe()
  const own = useSidebarSpaces().items.find((space) => isOwnPersonal(space, me?.user.id))?.id
  return useCallback(
    <N extends string | null>(space: { id: string; name: N }): N | string =>
      space.id === own ? t('spaces.mine') : space.name,
    [own, t],
  )
}

import { Search } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { useOpenSearch } from './SearchContext'

/** Opens the search from every page: as wide as a field where there is room. */
export function SearchButton() {
  const { t } = useTranslation()
  const openSearch = useOpenSearch()
  return (
    <Button
      variant="outline"
      size="sm"
      aria-label={t('search.title')}
      aria-keyshortcuts="Control+K Meta+K"
      onClick={openSearch}
      className="justify-start font-normal text-muted-foreground sm:w-full sm:max-w-sm sm:min-w-0 sm:flex-1"
    >
      <Search aria-hidden />
      <span className="truncate max-sm:hidden">{t('search.title')}</span>
      <kbd className="ml-auto rounded border px-1 text-xs max-sm:hidden">
        {t('search.shortcut')}
      </kbd>
    </Button>
  )
}

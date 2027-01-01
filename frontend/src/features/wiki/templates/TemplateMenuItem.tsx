import { LayoutTemplate } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import type { WikiPage } from '@/lib/api'
import { errorMessage } from '@/lib/errors'
import { notify } from '@/lib/notify'
import { useMarkTemplate } from './queries'

/** Offers the page as a template under „Neue Seite“, or no longer. */
export function TemplateMenuItem({ page }: { page: WikiPage }) {
  const { t } = useTranslation()
  const mark = useMarkTemplate(page)
  const say = (text: string, tone?: 'error') => notify({ id: 'template', text, tone })
  return (
    <DropdownMenuItem
      onSelect={() => {
        // Not `mutate`'s callbacks: the menu is gone when the answer comes.
        mark.mutateAsync(!page.is_template).then(
          (marked) =>
            say(t(marked.is_template ? 'wiki.template.marked' : 'wiki.template.unmarked', marked)),
          (error: unknown) => say(errorMessage(t, error), 'error'),
        )
      }}
    >
      <LayoutTemplate aria-hidden />
      {t(page.is_template ? 'wiki.template.unmark' : 'wiki.template.use')}
    </DropdownMenuItem>
  )
}

import { useEffect, useState, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'

interface Section {
  id: string
  title: string
}

const same = (a: Section[], b: Section[]) =>
  a.length === b.length && a.every((s, i) => s.id === b[i]?.id && s.title === b[i]?.title)

/** Below this many sections a page is seen at a glance. */
const WORTH_LISTING = 3

/** "Auf dieser Seite": a link to each section of a long page. It reads the headings that
 *  are there (`level` with an id, inside `within`), so a part someone may not see is not
 *  listed, and one that loads later joins. */
export function PageSections({
  within,
  level,
}: {
  within: RefObject<HTMLElement | null>
  level: 'h2' | 'h3'
}) {
  const { t } = useTranslation()
  const [sections, setSections] = useState<Section[]>([])
  useEffect(() => {
    const page = within.current
    if (!page) return
    const read = () => {
      const found = [...page.querySelectorAll<HTMLElement>(`${level}[id]`)].map((heading) => ({
        id: heading.id,
        title: heading.textContent.trim(),
      }))
      setSections((before) => (same(before, found) ? before : found))
    }
    read()
    const observer = new MutationObserver(read)
    observer.observe(page, { childList: true, subtree: true, characterData: true })
    return () => observer.disconnect()
  }, [within, level])
  if (sections.length < WORTH_LISTING) return null
  return (
    <nav
      aria-label={t('common.onThisPage')}
      className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-sm"
    >
      <span aria-hidden className="text-muted-foreground">
        {t('common.onThisPage')}
      </span>
      {sections.map((section) => (
        <a
          key={section.id}
          href={`#${section.id}`}
          className="rounded-sm underline underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        >
          {section.title}
        </a>
      ))}
    </nav>
  )
}

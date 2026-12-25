import { useContext } from 'react'
import { useTranslation } from 'react-i18next'
import { InLink } from './inLink'

/** Whether an address is this app's own, read as the browser reads it. */
function isLocal(src: string): boolean {
  try {
    return new URL(src, window.location.href).origin === window.location.origin
  } catch {
    return false
  }
}

/** The size Obsidian writes beside a picture's words: `Plan|300`, `300x200`. */
function sized(alt: string): { alt: string; width?: string; height?: string } {
  const match = /^(?:(.*)\|)?(\d{1,4})(?:x(\d{1,4}))?$/s.exec(alt)
  if (!match) return { alt }
  return { alt: match[1] ?? '', width: match[2], height: match[3] }
}

/** An image of a page. Only this app's own load: the Content-Security-Policy refuses any
 *  other host, so one from elsewhere shows as its words, with a link to it (audit 5,
 *  AU5-12); without the link inside another one and where `linked` is false. */
export function PageImage({ src, alt, linked }: { src: string; alt: string; linked: boolean }) {
  const { t } = useTranslation()
  const inLink = useContext(InLink)
  if (isLocal(src)) return <img src={src} {...sized(alt)} />
  const words = alt ? t('wiki.links.outsideImage', { alt }) : t('wiki.links.outsideImageUnnamed')
  if (!linked || inLink) return <span className="text-muted-foreground italic">{words}</span>
  return (
    <a href={src} target="_blank" rel="noopener noreferrer" className="italic">
      {words}
    </a>
  )
}

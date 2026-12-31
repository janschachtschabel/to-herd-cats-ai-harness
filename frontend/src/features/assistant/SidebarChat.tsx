import { Link } from '@tanstack/react-router'
import { MessageCircleMore } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { navLinkActive, navLinkClass } from '@/app/shell/navStyles'
import { useAssistant } from './queries'

/** The way to the AI chat, for whoever may chat now, and for whoever has chats while it is
 *  switched off or no model is assigned to them: to read or delete them. It is on until an administrator switches
 *  it off in the administration. */
export function SidebarChat() {
  const { t } = useTranslation()
  const assistant = useAssistant().data
  if (!assistant?.available && !assistant?.has_chats) return null
  return (
    <Link to="/chat" className={navLinkClass} activeProps={navLinkActive}>
      <MessageCircleMore className="size-4 shrink-0" aria-hidden />
      <span className="flex-1">{t('assistant.nav')}</span>
    </Link>
  )
}

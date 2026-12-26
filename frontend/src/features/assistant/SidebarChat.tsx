import { Link } from '@tanstack/react-router'
import { MessageCircleMore } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { navLinkActive, navLinkClass } from '@/app/shell/navStyles'
import { useAssistant } from './queries'

/** The way to the AI chat, for whoever may chat now. An administrator who has not set it
 *  up yet finds it in the administration. */
export function SidebarChat() {
  const { t } = useTranslation()
  const assistant = useAssistant()
  if (!assistant.data?.available) return null
  return (
    <Link to="/chat" className={navLinkClass} activeProps={navLinkActive}>
      <MessageCircleMore className="size-4 shrink-0" aria-hidden />
      <span className="flex-1">{t('assistant.nav')}</span>
    </Link>
  )
}

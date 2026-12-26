import { Link } from '@tanstack/react-router'
import { MessageCircleMore } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { navLinkActive, navLinkClass } from '@/app/shell/navStyles'
import { useAssistant, useChats } from './queries'

/** The way to the AI chat, for whoever may chat now, and while it is switched off for
 *  whoever has chats: to read or delete them. An administrator who has not set it up yet
 *  finds it in the administration. */
export function SidebarChat() {
  const { t } = useTranslation()
  const assistant = useAssistant()
  const off = assistant.data?.available === false && assistant.data.agent_id !== null
  const chats = useChats(off)
  if (!assistant.data?.available && !(off && chats.items.length > 0)) return null
  return (
    <Link to="/chat" className={navLinkClass} activeProps={navLinkActive}>
      <MessageCircleMore className="size-4 shrink-0" aria-hidden />
      <span className="flex-1">{t('assistant.nav')}</span>
    </Link>
  )
}

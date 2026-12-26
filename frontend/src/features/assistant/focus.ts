import { useLocation } from '@tanstack/react-router'

/** Where the focus goes on the chat's page one is led to: into the field one goes on
 *  writing in, or to the page's heading once what one stood on is gone. Whoever comes
 *  another way keeps the browser's own beginning. */
type ChatFocus = 'field' | 'heading'

declare module '@tanstack/react-router' {
  interface HistoryState {
    chatFocus?: ChatFocus
  }
}

export function useChatFocus(): ChatFocus | undefined {
  return useLocation({ select: (location) => location.state.chatFocus })
}

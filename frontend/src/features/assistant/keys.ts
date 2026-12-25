/** The query keys of the AI chat. */
export const assistantKeys = {
  all: ['assistant'] as const,
  /** Whether there is a chat for me, and what it may do. */
  state: ['assistant', 'state'] as const,
  chats: ['assistant', 'chats'] as const,
}

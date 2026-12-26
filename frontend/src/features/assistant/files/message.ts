import type { ChatFile } from './store'

/** The message with its stored files as links: that is how the AI finds them. */
export function withFiles(text: string, files: readonly ChatFile[]): string {
  const links = files.flatMap(({ attachment }) =>
    attachment ? [`[${label(attachment.filename)}](/api/attachments/${attachment.id})`] : [],
  )
  return [text.trim(), links.join('\n')].filter(Boolean).join('\n\n')
}

/** A file's name as a link's text: nothing in it may end the link or format it. */
function label(name: string): string {
  return name.replace(/[[\]]/g, (c) => (c === '[' ? '(' : ')')).replace(/[\\`*_<>~]/g, '\\$&')
}

import { useNavigate } from '@tanstack/react-router'
import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from 'react'
import { useTranslation } from 'react-i18next'
import { ComposerField, MAX_CHARS } from '@/features/messaging/conversation/ComposerField'
import { draftKey, getDraft, setDraft } from '@/features/messaging/conversation/drafts'
import { PageHeader } from '@/features/shared/states'
import { errorMessage } from '@/lib/errors'
import { EXAMPLES, readsFiles } from './areas'
import { ChatWelcome } from './ChatWelcome'
import { fileDrop } from './files/drop'
import { useComposerFiles } from './files/useComposerFiles'
import { useChatFocus } from './focus'
import { useBeginChat, type AreaState } from './queries'

/** The chat that does not exist yet: what one types and attaches here waits under it. */
const NEW = 'new-chat'
const DRAFT = draftKey(NEW, null)

/** How a chat begins: the field to write in, what the chat can do here and examples. The
 *  chat is made with its first message, so none is ever left empty. */
export function ChatStart({
  areas,
  withoutTools,
  field,
}: {
  areas: readonly AreaState[]
  withoutTools: boolean
  field: RefObject<HTMLTextAreaElement | null>
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const focus = useChatFocus()
  const files = useComposerFiles(NEW, readsFiles(areas))
  const [text, setText] = useState(() => getDraft(DRAFT))
  const begin = useBeginChat(() => {
    setDraft(DRAFT, '')
    files?.onSent()
  })
  const whole = files ? files.bodyOf(text) : text
  const tooLong = whole.length > MAX_CHARS
  const something = text.trim() !== '' || files?.ready === true
  const sendable = something && !files?.waiting && !tooLong && !begin.isPending

  useEffect(() => {
    if (focus === 'field') field.current?.focus()
  }, [focus, field])

  const change = (value: string) => {
    setText(value)
    setDraft(DRAFT, value)
  }
  // An example is only written into the field: the person reads it over, goes on writing
  // behind it and sends it. It never takes the place of what she wrote herself.
  const chosen = useRef(false)
  useLayoutEffect(() => {
    if (!chosen.current || !field.current) return
    chosen.current = false
    field.current.focus()
    field.current.setSelectionRange(text.length, text.length)
  }, [text, field])
  const example = (picked: string) => {
    const examples = EXAMPLES.map(({ id }) => t(`assistant.examples.${id}`).trim())
    const own = text.trim() !== '' && !examples.includes(text.trim())
    chosen.current = true
    const next = own ? `${text.trimEnd()}\n${picked}` : picked
    if (next === text) field.current?.focus()
    change(next)
  }
  const submit = () => {
    if (!sendable) return
    begin.mutate(whole.trim(), {
      onSuccess: (chat) =>
        void navigate({
          to: '/chat/$chatId',
          params: { chatId: chat.id },
          state: { chatFocus: 'field' },
        }),
    })
  }

  return (
    <div className="flex flex-col gap-6" {...fileDrop(files?.onFiles)}>
      <div className="max-w-4xl">
        {files?.above}
        <ComposerField
          field={field}
          label={t('assistant.composer')}
          text={text}
          tooLong={tooLong}
          sendable={sendable}
          readOnly={begin.isPending}
          hint={t('messaging.composer.hintAlone')}
          action={files?.action}
          onSubmit={submit}
          onFiles={files?.onFiles}
          onChange={(event) => change(event.target.value)}
        />
        {begin.isError && (
          <p role="alert" className="mt-1 text-sm text-destructive">
            {errorMessage(t, begin.error)}
          </p>
        )}
      </div>
      <ChatWelcome areas={areas} withoutTools={withoutTools} onExample={example} />
    </div>
  )
}

/** The start page's one heading; it takes the focus after a chat was deleted. */
export function StartHeader() {
  const { t } = useTranslation()
  const heading = useRef<HTMLHeadingElement>(null)
  const focus = useChatFocus()
  useEffect(() => {
    if (focus === 'heading') heading.current?.focus()
  }, [focus])
  return (
    <PageHeader
      title={t('assistant.title')}
      description={t('assistant.intro')}
      headingRef={heading}
    />
  )
}

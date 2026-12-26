import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { draftKey, setDraft } from '@/features/messaging/conversation/drafts'
import { errorMessage } from '@/lib/errors'
import { EXAMPLES, readsFiles, usableAreas } from './areas'
import { useStartChat, type AreaState } from './queries'

/** Before the first question: what the chat may do here, and examples to begin with. */
export function ChatWelcome({
  areas,
  onStarted,
}: {
  areas: readonly AreaState[]
  onStarted: (chatId: string) => void
}) {
  const { t } = useTranslation()
  const start = useStartChat()
  const usable = usableAreas(areas)
  const begin = (text: string) =>
    start.mutate(undefined, {
      onSuccess: (chat) => {
        // Only written into the field: the person reads it over and sends it.
        setDraft(draftKey(chat.id, null), text)
        onStarted(chat.id)
      },
    })
  return (
    <div className="flex max-w-4xl flex-col gap-6">
      <section className="flex flex-col gap-2">
        <h2 className="text-base font-semibold">{t('assistant.welcome.can')}</h2>
        {usable.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t('assistant.welcome.onlyTalk')}</p>
        ) : (
          <ul className="list-disc pl-5 text-sm">
            {usable.map((area) => (
              <li key={area}>{t(`assistant.welcome.areas.${area}`)}</li>
            ))}
          </ul>
        )}
        {readsFiles(areas) && (
          <p className="text-sm text-muted-foreground">{t('assistant.welcome.files')}</p>
        )}
        <p className="text-sm text-muted-foreground">{t('assistant.welcome.rights')}</p>
      </section>
      <section className="flex flex-col gap-2">
        <h2 className="text-base font-semibold">{t('assistant.welcome.examples')}</h2>
        <ul className="flex flex-wrap gap-2">
          {EXAMPLES.filter(({ area }) => area === null || usable.includes(area)).map(({ id }) => {
            const text = t(`assistant.examples.${id}`)
            return (
              <li key={id}>
                <Button
                  type="button"
                  variant="outline"
                  className="h-auto whitespace-normal py-2 text-left"
                  disabled={start.isPending}
                  onClick={() => begin(text)}
                >
                  {text}
                </Button>
              </li>
            )
          })}
        </ul>
        {start.isError && (
          <p role="alert" className="text-sm text-destructive">
            {errorMessage(t, start.error)}
          </p>
        )}
      </section>
    </div>
  )
}

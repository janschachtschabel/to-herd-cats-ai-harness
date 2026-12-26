import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { EXAMPLES, readsFiles, usableAreas } from './areas'
import type { AreaState } from './queries'

/** Below the field of a new chat: what the chat may do here, and examples to begin with. */
export function ChatWelcome({
  areas,
  withoutTools,
  onExample,
}: {
  areas: readonly AreaState[]
  /** The person's model can use none of the areas. */
  withoutTools: boolean
  onExample: (text: string) => void
}) {
  const { t } = useTranslation()
  const usable = usableAreas(areas)
  return (
    <div className="flex max-w-4xl flex-col gap-6">
      <section className="flex flex-col gap-2">
        <h2 className="text-base font-semibold">{t('assistant.welcome.can')}</h2>
        {usable.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            {t(withoutTools ? 'assistant.welcome.withoutTools' : 'assistant.welcome.onlyTalk')}
          </p>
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
                  onClick={() => onExample(text)}
                >
                  {text}
                </Button>
              </li>
            )
          })}
        </ul>
      </section>
    </div>
  )
}

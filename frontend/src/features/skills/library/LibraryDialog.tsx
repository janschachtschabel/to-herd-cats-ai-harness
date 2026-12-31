import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FormActions, SaveError } from '@/features/shared/forms'
import { LanguageChoice } from './LanguageChoice'
import { LibraryList } from './LibraryList'
import { LibraryPreview } from './LibraryPreview'
import { useAdoptSkills, useLibrary, type LibraryAdoption } from './queries'
import { languageOf } from './state'

/** The shipped skill library against a target (a space, or the organisation:
 *  `spaceId` null): pick skills and adopt them as ordinary skills of the target. Nothing
 *  is assigned to an agent by itself, and a name the target holds is never overwritten.
 *  Their instructions come in German and English, the interface's language first.
 *  `onAdopted`: the opener assigns what was adopted (an agent's page), and `after` says
 *  so in place of the hint that nobody has them yet. */
export function LibraryDialog({
  open,
  spaceId,
  where,
  after,
  onAdopted,
  onOpenChange,
}: {
  open: boolean
  spaceId: string | null
  where?: ReactNode
  after?: ReactNode
  onAdopted?: (skillIds: string[]) => void
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>{t('skills.library.title')}</DialogTitle>
          <DialogDescription>{t('skills.library.description')}</DialogDescription>
        </DialogHeader>
        {open && (
          <Library
            key={spaceId ?? 'org'}
            spaceId={spaceId}
            where={where}
            after={after}
            onAdopted={onAdopted}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function Library({
  spaceId,
  where,
  after,
  onAdopted,
  onDone,
}: {
  spaceId: string | null
  where?: ReactNode
  after?: ReactNode
  onAdopted?: ((skillIds: string[]) => void) | undefined
  onDone: () => void
}) {
  const { t, i18n } = useTranslation()
  const [language, setLanguage] = useState(() => languageOf(i18n.language))
  const library = useLibrary(spaceId)
  const adopt = useAdoptSkills(spaceId)
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set())
  const [previewing, setPreviewing] = useState<string | null>(null)

  const toggle = (name: string) =>
    setSelected((now) => {
      const next = new Set(now)
      if (!next.delete(name)) next.add(name)
      return next
    })

  if (adopt.data) return <Result result={adopt.data} after={after} onDone={onDone} />
  if (previewing)
    return (
      <LibraryPreview
        name={previewing}
        spaceId={spaceId}
        language={language}
        onLanguage={setLanguage}
        onBack={() => setPreviewing(null)}
      />
    )
  return (
    <div className="flex flex-col gap-4">
      <Alert>
        <AlertDescription>{t('skills.library.safe')}</AlertDescription>
      </Alert>
      {where}
      <LanguageChoice value={language} onChange={setLanguage} />
      <LibraryList
        library={library}
        language={language}
        selected={selected}
        onToggle={toggle}
        onPreview={setPreviewing}
      />
      <SaveError error={adopt.error} />
      <FormActions>
        <Button type="button" variant="outline" onClick={onDone}>
          {t('actions.cancel')}
        </Button>
        <Button
          type="button"
          disabled={selected.size === 0 || adopt.isPending}
          onClick={() =>
            adopt.mutate(
              { names: [...selected], language },
              { onSuccess: (made) => onAdopted?.(made.adopted.map((a) => a.skill_id)) },
            )
          }
        >
          {t('skills.library.adopt', { count: selected.size })}
        </Button>
      </FormActions>
    </div>
  )
}

function Result({
  result,
  after,
  onDone,
}: {
  result: LibraryAdoption
  after?: ReactNode
  onDone: () => void
}) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-3 text-sm">
      <div role="status" className="flex flex-col gap-2">
        <p className="font-medium">
          {t('skills.library.adopted', { count: result.adopted.length })}
        </p>
        {result.adopted.length > 0 && (
          <ul className="list-inside list-disc">
            {result.adopted.map((a) => (
              <li key={a.skill_id} className="font-mono text-xs">
                {a.name}
              </li>
            ))}
          </ul>
        )}
        {result.skipped.length > 0 && (
          <>
            <p className="font-medium">
              {t('skills.library.skipped', { count: result.skipped.length })}
            </p>
            <ul className="flex flex-col gap-1">
              {result.skipped.map((s) => (
                <li key={s.name}>
                  <span className="font-mono text-xs">{s.name}</span>:{' '}
                  {t(`skills.library.reasons.${s.reason}`)}
                </li>
              ))}
            </ul>
          </>
        )}
        <div className="text-muted-foreground">{after ?? t('skills.library.assignHint')}</div>
      </div>
      <FormActions>
        <Button onClick={onDone}>{t('actions.close')}</Button>
      </FormActions>
    </div>
  )
}

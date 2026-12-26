import { useId } from 'react'
import type { UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { HelpRadio } from '@/features/shared/help/HelpRadio'
import { LoadMore } from '@/features/shared/states'
import type { TokenValues } from './form'
import { useSpaceName } from '@/features/spaces/useSpaceName'

/** The spaces one may limit a token to: those its owner reads (an external agent: its
 *  spaces), as far as loaded. */
export interface SpaceChoices {
  items: readonly { id: string; name: string }[]
  isPending: boolean
  hasMore: boolean
  loadingMore: boolean
  moreError: unknown
  loadMore: () => void
}

const MODES = ['read', 'write'] as const

/** Read only, or read and write (what each lets a client do, in words). */
export function ModeFields({
  form,
  forAgent,
}: {
  form: UseFormReturn<TokenValues>
  forAgent: boolean
}) {
  const { t } = useTranslation()
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium">{t('tokens.fields.mode')}</legend>
      {MODES.map((mode) => (
        <HelpRadio
          key={mode}
          value={mode}
          {...form.register('mode')}
          label={t(`tokens.modes.${mode}`)}
          help={t(forAgent ? `tokens.modes.agentExplain.${mode}` : `tokens.modes.explain.${mode}`)}
        />
      ))}
    </fieldset>
  )
}

/** All of the owner's spaces, or chosen ones (at least one). */
export function ScopeFields({
  form,
  spaces,
  forAgent,
}: {
  form: UseFormReturn<TokenValues>
  spaces: SpaceChoices
  forAgent: boolean
}) {
  const { t } = useTranslation()
  const nameOf = useSpaceName()
  const scopeId = useId()
  const scope = form.watch('scope')
  const chosen = form.watch('space_ids')
  const error = form.formState.errors.space_ids
  const toggle = (id: string, on: boolean) =>
    form.setValue('space_ids', on ? [...chosen, id] : chosen.filter((c) => c !== id), {
      shouldValidate: form.formState.isSubmitted,
    })
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium">{t('tokens.fields.scope')}</legend>
      <p id={`${scopeId}-hint`} className="text-xs text-muted-foreground">
        {t('tokens.scope.hint')}
      </p>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="radio"
          value="all"
          className="accent-primary"
          aria-describedby={`${scopeId}-hint`}
          {...form.register('scope')}
        />
        {forAgent ? t('tokens.scope.allAgent') : t('tokens.scope.all')}
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="radio"
          value="chosen"
          className="accent-primary"
          aria-describedby={`${scopeId}-hint`}
          {...form.register('scope')}
        />
        {t('tokens.scope.chosen')}
      </label>
      {scope === 'chosen' && (
        <div className="ml-6 flex flex-col gap-1.5">
          {spaces.isPending ? (
            <p className="text-xs text-muted-foreground">{t('states.loading')}</p>
          ) : spaces.items.length === 0 ? (
            <p className="text-xs text-muted-foreground">{t('tokens.scope.none')}</p>
          ) : (
            <ul className="flex max-h-48 flex-col gap-1 overflow-y-auto rounded-md border p-2">
              {spaces.items.map((space) => (
                <li key={space.id}>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      className="size-4 accent-primary"
                      checked={chosen.includes(space.id)}
                      onChange={(event) => toggle(space.id, event.target.checked)}
                    />
                    {nameOf(space)}
                  </label>
                </li>
              ))}
            </ul>
          )}
          <LoadMore
            hasMore={spaces.hasMore}
            loading={spaces.loadingMore}
            error={spaces.moreError}
            onLoad={spaces.loadMore}
          />
          {error && (
            <p role="alert" className="text-xs text-destructive">
              {t('tokens.scope.required')}
            </p>
          )}
        </div>
      )}
    </fieldset>
  )
}

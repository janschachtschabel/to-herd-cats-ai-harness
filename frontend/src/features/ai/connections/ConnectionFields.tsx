import { useId } from 'react'
import type { UseFormReturn } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { Input } from '@/components/ui/input'
import { NativeSelect } from '@/components/ui/native-select'
import { Textarea } from '@/components/ui/textarea'
import { Field } from '@/features/shared/forms'
import { FieldHelp } from '@/features/shared/help/FieldHelp'
import { HelpCheck } from '@/features/shared/help/HelpCheck'
import { CONNECTION_KINDS, DATA_LOCATIONS, PARAM_FAMILIES, PURPOSES } from '../display'
import { movesServer, REASONING_EFFORTS, type ConnectionValues, type SecretMode } from './form'

/** The fields of a connection. The kind is fixed once created; the secret is only
 *  ever written (a value, an environment variable, or removed), never read back; an
 *  address on another server than `storedUrl` asks for it again. */
export function ConnectionFields({
  form,
  creating = false,
  secretSet = false,
  storedUrl = '',
}: {
  form: UseFormReturn<ConnectionValues>
  creating?: boolean
  secretSet?: boolean
  storedUrl?: string
}) {
  const { t } = useTranslation()
  const id = useId()
  const errors = form.formState.errors
  const mode = form.watch('secretMode')
  const needsKey = secretSet && movesServer(storedUrl, form.watch('base_url'))
  const modes: SecretMode[] = creating ? ['value', 'env', 'none'] : ['keep', 'value', 'env', 'none']
  const baseUrl = form.register('base_url', {
    onChange: () => {
      const { base_url, secretMode } = form.getValues()
      if (secretSet && secretMode === 'keep' && movesServer(storedUrl, base_url))
        form.setValue('secretMode', 'value')
    },
  })
  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={t('ai.connections.fields.name')} error={errors.name?.message}>
          {(props) => <Input {...props} autoFocus={creating} {...form.register('name')} />}
        </Field>
        <Field
          label={t('ai.connections.fields.kind')}
          hint={creating ? t('ai.connections.kindHint') : t('ai.connections.kindFixed')}
        >
          {(props) => (
            <NativeSelect {...props} disabled={!creating} {...form.register('kind')}>
              {CONNECTION_KINDS.map((kind) => (
                <option key={kind} value={kind}>
                  {t(`ai.kinds.${kind}`)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      </div>
      <Field
        label={t('ai.connections.fields.baseUrl')}
        hint={t('ai.connections.baseUrlHint')}
        error={errors.base_url?.message}
      >
        {(props) => <Input {...props} type="url" inputMode="url" {...baseUrl} />}
      </Field>
      <fieldset className="flex flex-col gap-2 rounded-lg border p-3">
        <legend className="px-1 text-sm font-medium">{t('ai.connections.fields.secret')}</legend>
        {!creating && (
          <p className="text-xs text-muted-foreground">
            {secretSet ? t('ai.connections.secretStored') : t('ai.connections.secretMissing')}
          </p>
        )}
        <p role="status" className="text-sm font-medium empty:hidden">
          {needsKey && t('ai.connections.secretForNewServer')}
        </p>
        <FieldHelp id={`${id}-secret-hint`}>{t('ai.connections.secretModeHint')}</FieldHelp>
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {modes.map((value) => (
            <label key={value} className="inline-flex items-center gap-1.5 text-sm">
              <input
                type="radio"
                value={value}
                disabled={value === 'keep' && needsKey}
                aria-describedby={`${id}-secret-hint`}
                {...form.register('secretMode')}
              />
              {t(`ai.connections.secretModes.${value}`)}
            </label>
          ))}
        </div>
        {mode === 'value' && (
          <Field label={t('ai.connections.fields.secretValue')} error={errors.secretValue?.message}>
            {(props) => (
              <Input
                {...props}
                type="password"
                autoComplete="new-password"
                aria-required={creating ? undefined : needsKey}
                {...form.register('secretValue')}
              />
            )}
          </Field>
        )}
        {mode === 'env' && (
          <Field
            label={t('ai.connections.fields.secretEnv')}
            hint={t('ai.connections.secretEnvHint')}
            error={errors.secretEnv?.message}
          >
            {(props) => (
              <Input
                {...props}
                autoComplete="off"
                placeholder={t('ai.connections.secretEnvPlaceholder')}
                {...form.register('secretEnv')}
              />
            )}
          </Field>
        )}
      </fieldset>
      <Field
        label={t('ai.connections.fields.models')}
        hint={t('ai.connections.modelsHint')}
        error={errors.models?.message}
      >
        {(props) => <Textarea {...props} rows={3} {...form.register('models')} />}
      </Field>
      <Field
        label={t('ai.connections.fields.prices')}
        hint={t('ai.connections.pricesHint')}
        error={errors.prices?.message}
      >
        {(props) => <Textarea {...props} rows={2} {...form.register('prices')} />}
      </Field>
      <div className="grid gap-4 sm:grid-cols-3">
        <Field
          label={t('ai.connections.fields.dataLocation')}
          hint={t('ai.connections.dataLocationHint')}
        >
          {(props) => (
            <NativeSelect {...props} {...form.register('data_location')}>
              {DATA_LOCATIONS.map((location) => (
                <option key={location} value={location}>
                  {t(`ai.locations.${location}`)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
        <Field label={t('ai.connections.fields.purpose')} hint={t('ai.connections.purposeHint')}>
          {(props) => (
            <NativeSelect {...props} {...form.register('purpose')}>
              {PURPOSES.map((purpose) => (
                <option key={purpose} value={purpose}>
                  {t(`ai.purposes.${purpose}`)}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
        <Field
          label={t('ai.connections.fields.paramFamily')}
          hint={t('ai.connections.paramFamilyHint')}
        >
          {(props) => (
            <NativeSelect {...props} {...form.register('param_family')}>
              {creating && <option value="">{t('ai.connections.paramFamilyAuto')}</option>}
              {PARAM_FAMILIES.map((family) => (
                <option key={family} value={family}>
                  {family}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
        <Field
          label={t('ai.connections.fields.reasoningEffort')}
          hint={t('ai.connections.reasoningEffortHint')}
        >
          {(props) => (
            <NativeSelect {...props} {...form.register('reasoning_effort')}>
              <option value="">{t('ai.connections.reasoningEffortDefault')}</option>
              {effortChoices(form.getValues('reasoning_effort')).map((effort) => (
                <option key={effort} value={effort}>
                  {effort}
                </option>
              ))}
            </NativeSelect>
          )}
        </Field>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          label={t('ai.connections.fields.maxConcurrency')}
          hint={t('ai.connections.maxConcurrencyHint')}
          error={errors.max_concurrency?.message}
        >
          {(props) => (
            <Input
              {...props}
              type="number"
              min={1}
              {...form.register('max_concurrency', { valueAsNumber: true })}
            />
          )}
        </Field>
        <Field
          label={t('ai.connections.fields.requestsPerMinute')}
          hint={t('ai.connections.requestsPerMinuteHint')}
          error={errors.requests_per_minute?.message}
        >
          {(props) => (
            <Input
              {...props}
              type="number"
              min={1}
              {...form.register('requests_per_minute', { valueAsNumber: true })}
            />
          )}
        </Field>
      </div>
      <HelpCheck
        label={t('ai.connections.fields.enabled')}
        help={t('ai.connections.enabledHint')}
        {...form.register('enabled')}
      />
    </>
  )
}

/** The efforts offered, with a stored one outside the list kept as a choice. */
function effortChoices(stored: string): string[] {
  const offered: string[] = [...REASONING_EFFORTS]
  return stored && !offered.includes(stored) ? [...offered, stored] : offered
}

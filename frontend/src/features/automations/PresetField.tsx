import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import { Field } from '@/features/shared/forms'
import type { AutomationValues } from './form'
import { presetPatch, presetsFor, type PresetId } from './presets'

/** "Mit einer Vorlage beginnen": fills the form with a ready-made task. An instruction
 *  one typed oneself is kept; one a template wrote is replaced by the next one's. */
export function PresetField({
  values,
  inSpace,
  manages,
  onChange,
}: {
  values: AutomationValues
  inSpace: boolean
  /** Whether a rule of the reader's may stand in a channel here. */
  manages: boolean
  onChange: (patch: Partial<AutomationValues>) => void
}) {
  const { t } = useTranslation()
  const [chosen, setChosen] = useState<PresetId | ''>('')
  const words = (id: PresetId) => t(`automations.presets.${id}.instruction`)
  const pick = (id: PresetId | '') => {
    const untouched =
      values.instruction.trim() === '' || (chosen !== '' && values.instruction === words(chosen))
    setChosen(id)
    if (id === '') {
      if (untouched) onChange({ instruction: '' })
      return
    }
    onChange({ ...presetPatch(id), ...(untouched && { instruction: words(id) }) })
  }
  return (
    <Field
      label={t('automations.presets.label')}
      hint={t(chosen ? `automations.presets.${chosen}.hint` : 'automations.presets.hint')}
    >
      {(props) => (
        <NativeSelect
          {...props}
          value={chosen}
          onChange={(e) => pick(e.target.value as PresetId | '')}
        >
          <option value="">{t('automations.presets.none')}</option>
          {presetsFor(inSpace, manages).map((id) => (
            <option key={id} value={id}>
              {t(`automations.presets.${id}.name`)}
            </option>
          ))}
        </NativeSelect>
      )}
    </Field>
  )
}

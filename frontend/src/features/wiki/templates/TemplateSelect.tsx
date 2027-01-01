import type { ComponentProps } from 'react'
import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import type { TreeNode } from '@/lib/api'
import { BUILT_IN } from './choice'

/** What a new page starts with: nothing, a template of the space, or one that is built in. */
export function TemplateSelect({
  nodes,
  ...props
}: { nodes: readonly TreeNode[] } & ComponentProps<typeof NativeSelect>) {
  const { t, i18n } = useTranslation()
  const own = nodes
    .filter((node) => node.is_template)
    .sort((a, b) => a.title.localeCompare(b.title, i18n.language))
  return (
    <NativeSelect {...props}>
      <option value="">{t('wiki.template.none')}</option>
      {own.length > 0 && (
        <optgroup label={t('wiki.template.ofSpace')}>
          {own.map((node) => (
            <option key={node.id} value={node.id}>
              {node.title}
            </option>
          ))}
        </optgroup>
      )}
      <optgroup label={t('wiki.template.builtIn')}>
        {BUILT_IN.map((name) => (
          <option key={name} value={name}>
            {t(`wiki.template.${name}.name`)}
          </option>
        ))}
      </optgroup>
    </NativeSelect>
  )
}

import { useTranslation } from 'react-i18next'
import { NativeSelect } from '@/components/ui/native-select'
import type { TreeItem } from './tree'

const TOP = ''

type PageOption = { node: TreeItem; depth: number }

/** Pages as options of a picker, in tree order. Indented with no-break spaces, as a
 *  browser collapses ordinary ones in an option; `below`: levels to begin with. */
export function PageOptions({ options, below = 0 }: { options: PageOption[]; below?: number }) {
  return options.map(({ node, depth }) => (
    <option key={node.id} value={node.id}>
      {'\u00a0\u00a0'.repeat(depth + below) + node.title}
    </option>
  ))
}

/** A page picker in tree order (indented); the empty value is "top level". */
export function PageParentSelect({
  options,
  value,
  onChange,
  ...props
}: {
  options: PageOption[]
  value: string | null
  onChange: (value: string | null) => void
  id?: string
  'aria-invalid'?: boolean
  'aria-describedby'?: string
}) {
  const { t } = useTranslation()
  return (
    <NativeSelect
      {...props}
      value={value ?? TOP}
      onChange={(event) => onChange(event.target.value === TOP ? null : event.target.value)}
    >
      <option value={TOP}>{t('wiki.parent.top')}</option>
      <PageOptions options={options} below={1} />
    </NativeSelect>
  )
}

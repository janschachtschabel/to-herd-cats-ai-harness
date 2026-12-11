import { Search } from 'lucide-react'
import { useState, type FormEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { DriveItem } from '../queries'
import { ItemList, Trail } from './ItemList'
import { useAccountBrowse } from './queries'

/** A whole connection, for who manages it: its root, folder by folder, or a name
 *  searched (sent on Enter or the button, never while typing: each ask counts). The
 *  root is „Meine Ablage“ only for her own connection (review M11 R7-5). */
export function AccountBrowser({
  accountId,
  ownership,
  actions,
}: {
  accountId: string
  ownership: 'person' | 'space'
  actions?: (item: DriveItem) => ReactNode
}) {
  const { t } = useTranslation()
  const [steps, setSteps] = useState<{ id: string; name: string }[]>([])
  const [text, setText] = useState('')
  const [q, setQ] = useState<string | null>(null)
  const folder = steps.at(-1)?.id ?? null
  const listed = useAccountBrowse(accountId, folder, q)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    setQ(text.trim() || null)
  }
  return (
    <div className="flex flex-col gap-2">
      <form role="search" className="flex gap-2" onSubmit={submit}>
        <Input
          aria-label={t('drive.pick.search')}
          placeholder={t('drive.pick.searchPlaceholder')}
          maxLength={200}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <Button type="submit" size="sm" variant="outline">
          <Search aria-hidden />
          {t('drive.pick.searchGo')}
        </Button>
      </form>
      <Trail
        start={ownership === 'person' ? t('drive.pick.root') : t('drive.pick.spaceRoot')}
        steps={steps}
        onBack={(depth) => setSteps(steps.slice(0, depth))}
      />
      <ItemList
        listed={listed}
        onOpenFolder={(item) => {
          setSteps([...steps, { id: item.id, name: item.name }])
          setQ(null)
          setText('')
        }}
        actions={actions}
      />
    </div>
  )
}

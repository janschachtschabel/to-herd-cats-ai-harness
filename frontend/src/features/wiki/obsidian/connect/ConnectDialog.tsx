import { Download } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ConfirmDialog } from '@/features/shared/ConfirmDialog'
import { HelpLink } from '@/features/shared/help/HelpLink'
import { useWiki } from '../../WikiContext'
import { ConnectForm } from './ConnectForm'
import { ConnectionList } from './ConnectionList'
import { ConnectionSecret } from './ConnectionSecret'
import type { CreatedConnection } from './queries'

/** Connecting an Obsidian vault with this space (`obsidian.connect`): the plugin, a key
 *  shown once, and my connections. Closing while a new key is shown asks first. */
export function ConnectDialog({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  const { abilities } = useWiki()
  const [created, setCreated] = useState<CreatedConnection | null>(null)
  const [leaving, setLeaving] = useState(false)
  const close = () => {
    setCreated(null)
    setLeaving(false)
    onOpenChange(false)
  }
  return (
    <>
      <Dialog
        open={open}
        onOpenChange={(next) => {
          if (next) onOpenChange(true)
          else if (created) setLeaving(true)
          else close()
        }}
      >
        <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>{t('wiki.obsidian.title')}</DialogTitle>
            <DialogDescription>{t('wiki.obsidian.description')}</DialogDescription>
          </DialogHeader>
          {open && (
            <div className="flex min-w-0 flex-col gap-4">
              {created ? (
                <ConnectionSecret created={created} onDone={() => setCreated(null)} />
              ) : (
                <>
                  {!abilities.edit && (
                    <p className="text-sm font-medium">{t('wiki.obsidian.readOnly')}</p>
                  )}
                  <Steps />
                  <ConnectForm onCreated={setCreated} />
                </>
              )}
              <ConnectionList />
            </div>
          )}
        </DialogContent>
      </Dialog>
      <ConfirmDialog
        open={leaving}
        onOpenChange={setLeaving}
        title={t('wiki.obsidian.secret.leaveTitle')}
        text={t('wiki.obsidian.secret.leaveText')}
        confirmLabel={t('wiki.obsidian.secret.leave')}
        pending={false}
        error={null}
        onConfirm={close}
      />
    </>
  )
}

function Steps() {
  const { t } = useTranslation()
  return (
    <ol className="flex list-decimal flex-col gap-2 pl-5 text-sm">
      <li>
        <p>{t('wiki.obsidian.steps.download')}</p>
        <Button asChild variant="outline" size="sm" className="mt-2">
          <a href="/api/obsidian/plugin" download>
            <Download aria-hidden />
            {t('wiki.obsidian.downloadPlugin')}
          </a>
        </Button>
      </li>
      <li>{t('wiki.obsidian.steps.key')}</li>
      <li>{t('wiki.obsidian.steps.paste')}</li>
      <li className="list-none text-muted-foreground">
        <HelpLink doc="obsidian">{t('wiki.obsidian.help')}</HelpLink>
      </li>
    </ol>
  )
}

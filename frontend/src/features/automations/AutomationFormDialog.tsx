import { useTranslation } from 'react-i18next'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import type { Space } from '@/lib/api'
import { AutomationForm } from './AutomationForm'
import type { AutomationValues } from './form'
import type { Automation } from './queries'

/** Make an automation (`automation` absent; in `space` its places are the space's; an
 *  event rule may report into my DM, or, for who manages the space (`eventRules`), into
 *  a channel or ticket there; with `agent`, from that agent's page: it is
 *  chosen already and one stays there), or change one (its kind stays). */
export function AutomationFormDialog({
  open,
  onOpenChange,
  automation,
  space = null,
  eventRules = false,
  agent = null,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  automation?: Automation
  space?: Space | null
  eventRules?: boolean
  agent?: AutomationValues['agent']
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            {automation ? t('automations.form.editTitle') : t('automations.form.createTitle')}
          </DialogTitle>
          <DialogDescription>{t('automations.form.description')}</DialogDescription>
        </DialogHeader>
        {open && (
          <AutomationForm
            automation={automation}
            space={space}
            eventRules={eventRules}
            agent={agent}
            onDone={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

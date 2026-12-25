import { Pencil } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { AgentDialog } from '../AgentDialog'
import { ExternalAgentDialog } from '../external/ExternalAgentDialog'
import type { Agent } from '../queries'

/** Name, description and status of the agent whose page this is, in the small window. */
export function EditBasics({ agent }: { agent: Agent }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  return (
    <>
      <Button variant="outline" onClick={() => setOpen(true)}>
        <Pencil aria-hidden />
        {t('agents.setup.basics')}
      </Button>
      {agent.kind === 'external' ? (
        <ExternalAgentDialog open={open} agent={agent} onOpenChange={setOpen} />
      ) : (
        <AgentDialog open={open} agent={agent} onOpenChange={setOpen} />
      )}
    </>
  )
}

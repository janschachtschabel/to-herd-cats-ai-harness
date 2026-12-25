import { Link } from '@tanstack/react-router'
import { Library, X } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { SaveError } from '@/features/shared/forms'
import { hasPermission, useMe } from '@/features/auth/queries'
import { EmptyState, ErrorState, LoadingState } from '@/features/shared/states'
import { LibraryDialog } from '@/features/skills/library/LibraryDialog'
import { useAgentSkills, useAgentSpaces, useSetAgentSkills } from '../adminQueries'
import { unavailableReason } from '../levels'
import type { Agent } from '../queries'
import { SetupSection } from '../setup/SetupSection'
import { AssignSkillsDialog } from './AssignSkillsDialog'

/** The agent's skills: in a run it sees each one's name and description and loads
 *  the text when it needs it. One it cannot use now says why. Skills adopted from the
 *  shipped library here are the agent's at once: they go to the organisation, those of a
 *  personal agent to its owner's own space. */
export function AgentSkillsPanel({ agent, onReload }: { agent: Agent; onReload: () => void }) {
  const { t } = useTranslation()
  const me = useMe()
  const agentId = agent.id
  const spaces = useAgentSpaces(agentId)
  const skills = useAgentSkills(agentId)
  const save = useSetAgentSkills(agentId)
  const [assigning, setAssigning] = useState(false)
  const [browsing, setBrowsing] = useState(false)
  const own = agent.owner_user_id === me?.user.id
  const home = own ? (spaces.items.find((space) => space.kind === 'personal')?.id ?? null) : null
  const adopts = agent.owner_user_id ? home !== null : hasPermission(me, 'skill.manage')
  const assignAdopted = (adopted: string[]) => {
    if (!skills.data || adopted.length === 0) return
    const held = skills.data.skills.map((skill) => skill.id)
    save.mutate({
      skill_ids: [...new Set([...held, ...adopted])],
      version: skills.data.version,
    })
  }

  return (
    <SetupSection
      id="agent-skills"
      title={t('agents.skills.title')}
      hint={t('agents.skills.hint')}
      actions={
        <>
          <Button size="sm" variant="outline" onClick={() => setAssigning(true)}>
            {t('agents.skills.assign')}
          </Button>
          {adopts && (
            <Button size="sm" variant="outline" onClick={() => setBrowsing(true)}>
              <Library aria-hidden />
              {t('skills.library.open')}
            </Button>
          )}
        </>
      }
    >
      {skills.isPending ? (
        <LoadingState rows={2} />
      ) : skills.isError ? (
        <ErrorState error={skills.error} onRetry={() => void skills.refetch()} />
      ) : skills.data.skills.length === 0 ? (
        <EmptyState text={t('agents.skills.empty')} />
      ) : (
        <ul aria-label={t('agents.skills.listLabel')} className="divide-y text-sm">
          {skills.data.skills.map((skill) => {
            const reason = unavailableReason(skill)
            const rest = skills.data.skills.filter((s) => s.id !== skill.id).map((s) => s.id)
            return (
              <li key={skill.id} className="flex items-start justify-between gap-2 py-2">
                <div className="min-w-0">
                  <Link
                    to="/skills/$skillId"
                    params={{ skillId: skill.id }}
                    className="font-medium underline-offset-4 hover:underline"
                  >
                    {skill.name}
                  </Link>
                  <p className="max-w-4xl text-muted-foreground">{skill.description}</p>
                  {reason && (
                    <Badge variant="destructive" className="mt-1 h-auto whitespace-normal">
                      {t(`agents.skills.unavailable.${reason}`)}
                    </Badge>
                  )}
                </div>
                <Button
                  size="icon-sm"
                  variant="ghost"
                  aria-label={t('agents.skills.removeNamed', { name: skill.name })}
                  disabled={save.isPending}
                  onClick={() => save.mutate({ skill_ids: rest, version: skills.data.version })}
                >
                  <X aria-hidden />
                </Button>
              </li>
            )
          })}
        </ul>
      )}
      <SaveError error={save.error} onReload={onReload} />
      {skills.data && (
        <AssignSkillsDialog
          open={assigning}
          agentId={agentId}
          assigned={skills.data.skills}
          version={skills.data.version}
          onOpenChange={setAssigning}
        />
      )}
      {skills.data && adopts && (
        <LibraryDialog
          open={browsing}
          spaceId={home}
          after={
            save.isError ? (
              <SaveError error={save.error} />
            ) : (
              t('agents.skills.adopted', { name: agent.name })
            )
          }
          onAdopted={assignAdopted}
          onOpenChange={setBrowsing}
        />
      )}
    </SetupSection>
  )
}

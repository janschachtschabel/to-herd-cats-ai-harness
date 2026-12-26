import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { isConflict, SaveError } from '@/features/shared/forms'
import type { Schemas } from '@/lib/api'
import { useSetAgentTools } from '../adminQueries'
import { splitTools, toolEntries, type AnyChoice } from '../levels'
import { BuiltInToolRow, ExternalToolRow } from './ToolRows'

interface Chosen {
  draft: Record<string, AnyChoice>
  base: number | null
}
const NOTHING: Chosen = { draft: {}, base: null }

/** The tools with their effective grant, folded behind how many are allowed. A tool of
 *  the catalog: the level's default, tightened to "only after approval" or "blocked"
 *  (never loosened); one the level does not reach is not available. Then the external
 *  servers' tools, grouped by server: each granted only with an entry. Tools above
 *  `reach` are left out (their entries are kept). `chat`: the AI chat's, which knows no
 *  levels. Saves all entries at once with
 *  the agent's version: after a 409 the fresh version is loaded and the choices made
 *  are kept. */
export function AgentToolsForm({
  shown,
  reach = 4,
  chat = false,
  onReload,
}: {
  shown: Schemas['AgentToolsOut']
  /** The highest level this agent can ever have (a personal one: 2). */
  reach?: number
  chat?: boolean
  onReload: () => void
}) {
  const { t } = useTranslation()
  const save = useSetAgentTools(shown.agent_id)
  // The choices made, and the version the first was made at: a change elsewhere is then a
  // conflict.
  const [{ draft, base }, setChosen] = useState<Chosen>(NOTHING)
  const choose = (name: string, choice: AnyChoice) =>
    setChosen((was) => ({
      draft: { ...was.draft, [name]: choice },
      base: was.base ?? shown.version,
    }))
  const within = shown.tools.filter((tool) => tool.level <= Math.max(reach, shown.level))
  const { builtIn, servers } = splitTools(within)
  const row = (tool: Schemas['AgentToolOut']) => ({
    tool,
    level: shown.level,
    chat,
    choice: draft[tool.name],
    onChoose: (choice: AnyChoice) => choose(tool.name, choice),
  })

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const version = isConflict(save.error) ? shown.version : (base ?? shown.version)
    // What was chosen while this was saved stays, over the version it made.
    const settle = (saved: Schemas['AgentToolsOut']) => {
      setChosen((now) => {
        const later = Object.entries(now.draft).filter(([name, c]) => draft[name] !== c)
        return later.length ? { draft: Object.fromEntries(later), base: saved.version } : NOTHING
      })
    }
    save.mutate({ tools: toolEntries(shown.tools, draft), version }, { onSuccess: settle })
  }

  return (
    <section
      aria-labelledby="agent-tools-heading"
      className="flex min-w-0 flex-col gap-3 rounded-lg border p-4"
    >
      <h2 id="agent-tools-heading" className="text-base font-semibold">
        {t('agents.tools.title')}
      </h2>
      <p className="max-w-4xl text-sm text-muted-foreground">
        {t(chat ? 'agents.tools.chatHint' : 'agents.tools.hint')}
      </p>
      <details>
        <summary className="cursor-pointer rounded-sm text-sm font-medium">
          {t('agents.tools.summary', {
            allowed: within.filter((tool) => tool.effective !== 'block').length,
            all: within.length,
          })}
        </summary>
        <form onSubmit={submit} className="mt-3 flex flex-col gap-3">
          <div className="overflow-x-auto">
            <table
              className="w-full text-sm"
              aria-label={t(chat ? 'agents.tools.chatTable' : 'agents.tools.tableLabel')}
            >
              <thead className="text-left text-xs text-muted-foreground">
                <tr>
                  <th className="py-1 pr-3 font-medium">{t('agents.tools.tool')}</th>
                  <th className="py-1 font-medium">{t('agents.tools.entry')}</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {builtIn.map((tool) => (
                  <BuiltInToolRow key={tool.name} {...row(tool)} />
                ))}
              </tbody>
              {servers.map((server) => (
                <tbody key={server.id} className="divide-y border-t-2">
                  <tr>
                    <th
                      scope="colgroup"
                      colSpan={2}
                      className="pt-4 pb-1 text-left text-sm font-semibold"
                    >
                      {t('agents.tools.external.group', { server: server.name })}
                      <span className="block text-xs font-normal text-muted-foreground">
                        {t('agents.tools.external.groupHint')}
                      </span>
                    </th>
                  </tr>
                  {server.tools.map((tool) => (
                    <ExternalToolRow key={tool.name} {...row(tool)} />
                  ))}
                </tbody>
              ))}
            </table>
          </div>
          <SaveError error={save.error} onReload={onReload} />
          <div>
            <Button type="submit" size="sm" disabled={save.isPending}>
              {t('agents.tools.save')}
            </Button>
          </div>
        </form>
      </details>
    </section>
  )
}

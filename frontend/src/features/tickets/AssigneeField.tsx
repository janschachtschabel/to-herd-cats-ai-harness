import { Pencil, UserRoundX, X } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/button'
import { DirectoryCombobox } from '@/features/directory/DirectoryCombobox'
import type { Ticket } from '@/lib/api'
import { canRelease, canTake, type TicketAbilities } from './abilities'
import { AssigneeLabel } from './parts'
import { FieldRow } from './FieldRow'
import { PickupBadge } from './PickupBadge'
import type { useTicketSave } from './useTicketSave'

const NONE = new Set<string>()

/** Who works on it. "Take" for an unassigned ticket (`ticket.edit`), "Let go" for
 *  one's own (or anyone's with `ticket.assign`), and with `ticket.assign` a picker of
 *  the people who may read the space's tickets and, for people with AI, the space's
 *  member agents (the directory offers them; the API refuses the rest). */
export function AssigneeField({
  ticket,
  abilities,
  meId,
  save,
}: {
  ticket: Ticket
  abilities: TicketAbilities
  meId: string | undefined
  save: ReturnType<typeof useTicketSave>
}) {
  const { t } = useTranslation()
  const [picking, setPicking] = useState(false)
  const take = canTake(ticket, abilities) && meId !== undefined
  const release = canRelease(ticket, abilities, meId)
  const actions = (release || abilities.assign) && (
    <>
      {release && (
        <Button
          size="icon-xs"
          variant="ghost"
          disabled={save.isPending}
          aria-label={t(
            ticket.assignee?.id === meId ? 'tickets.assign.release' : 'tickets.assign.clear',
          )}
          onClick={() => save.mutate({ assignee: null })}
        >
          <UserRoundX aria-hidden />
        </Button>
      )}
      {abilities.assign && (
        <Button
          size="icon-xs"
          variant="ghost"
          aria-label={t(picking ? 'actions.cancel' : 'tickets.assign.choose')}
          onClick={() => setPicking((open) => !open)}
        >
          {picking ? <X aria-hidden /> : <Pencil aria-hidden />}
        </Button>
      )}
    </>
  )
  return (
    <FieldRow label={t('tickets.fields.assignee')} editable={picking} action={actions}>
      {(id) => (
        <div className="flex flex-col gap-2">
          {picking ? (
            <DirectoryCombobox
              control={{ id }}
              selected={null}
              exclude={NONE}
              spaceId={ticket.space_id}
              onSelect={(entry) => {
                if (!entry || entry.type === 'group') return
                setPicking(false)
                save.mutate({ assignee: { type: entry.type, id: entry.id } })
              }}
            />
          ) : (
            <span id={id} aria-labelledby={`${id}-label`} className="flex flex-col gap-1">
              <AssigneeLabel assignee={ticket.assignee} />
              {ticket.awaiting_pickup && (
                <span>
                  <PickupBadge />
                </span>
              )}
            </span>
          )}
          {take && (
            <Button
              size="sm"
              variant="outline"
              className="self-start"
              disabled={save.isPending}
              onClick={() => save.mutate({ assignee: { type: 'user', id: meId } })}
            >
              {t('tickets.assign.take')}
            </Button>
          )}
        </div>
      )}
    </FieldRow>
  )
}

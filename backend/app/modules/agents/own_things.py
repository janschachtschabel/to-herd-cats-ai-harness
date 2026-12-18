"""Whose own things a run may use (plan M11 decisions 19 and 21, J7): a person's own
connection to a provider (her Drive connection now; her mailbox in task 18) serves a
run only where the run works for her alone.

- `person_of(ctx)`: the person whose own things this run may use: in her DM alone with
  the agent (`alone_with()`), or in a run of her own automation (one-off, recurring,
  heartbeat: the run's person is the automation's owner); never in an event rule's run
  (its trigger is someone else's doing), asked first, so not even where a rule's run
  sits in her DM alone (review R18-4; `automations/placing.check` refuses that place
  today, this rule does not rest on it), never anywhere else. None otherwise.

What such a use reads marks the run (`Reads.personal`) and notes her personal space
and the space of what it read in `Reads.own_spaces`: the policy counts them, the mark
keeps what the run writes to her (`personal_mark.py`)."""

import uuid

from app.modules.agents.toolbox.base import ToolContext


async def person_of(ctx: ToolContext) -> uuid.UUID | None:
    if ctx.run.event_rule:  # first, wherever the rule's run sits (review R18-4)
        return None
    alone = await ctx.alone_with()
    if alone is not None:
        return alone
    return ctx.run.user_id if ctx.run.own_automation else None

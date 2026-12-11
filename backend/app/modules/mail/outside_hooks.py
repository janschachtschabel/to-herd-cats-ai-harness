"""What `mail` answers the agents' outside mark (plan M11 decision 20, task 18): which
tickets and messages came from a mail (a `mail_ref`: taken over by hand or by the
intake). Registered with `tickets` and `messaging` when this module is imported
(`agents/outside_mark.py` imports it), so neither of them imports `mail`."""

from app.modules.mail.ref_repository import messages_from_outside, tickets_from_outside
from app.modules.messaging.agent_hooks import register_outside_messages
from app.modules.tickets.agent_hooks import register_outside_tickets

register_outside_tickets(tickets_from_outside)
register_outside_messages(messages_from_outside)

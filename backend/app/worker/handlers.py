"""Every module that registers outbox handlers. Importing this module registers them
all in `registry.REGISTRY`; the worker does so before it starts (`main.py`)."""

import app.modules.agents.hooks  # noqa: F401 -- what messaging asks of agents (runs, names)
import app.modules.automations.handlers  # noqa: F401 -- automation_events (event rules)
import app.modules.boards.handlers  # noqa: F401 -- board_live
import app.modules.calendars.handlers  # noqa: F401 -- calendar_live
import app.modules.drive.handlers  # noqa: F401 -- drive_live
import app.modules.mail.handlers  # noqa: F401 -- mail_live
import app.modules.messaging.handlers  # noqa: F401 -- notify_on_message, publish_live, page_timeline
import app.modules.page_watch.handlers  # noqa: F401 -- notify_on_page_watch
import app.modules.proposals.handlers  # noqa: F401 -- proposal_timeline, notify_on_proposal
import app.modules.skills.proposal_handlers  # noqa: F401 -- notify_on_skill_proposal
import app.modules.tickets.handlers  # noqa: F401 -- ticket_timeline, notify_on_ticket
import app.modules.users.handlers  # noqa: F401 -- notify_on_signup
import app.modules.wiki.review_handlers  # noqa: F401 -- notify_on_review_due
import app.modules.wiki_care.handlers  # noqa: F401 -- wiki_care_import

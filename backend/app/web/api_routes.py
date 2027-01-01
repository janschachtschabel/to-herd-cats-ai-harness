"""Every route under `/api`, in the order they are matched (`create_public_app` in
`public.py` includes it). A route that shares a path prefix with a later one is named
first where its comment says so."""

from fastapi import APIRouter, Depends

from app.demo.router import router as demo_router
from app.modules.agents import fresh_start_router, run_router
from app.modules.agents import router as agents_router
from app.modules.agents import spaces_router as agent_spaces
from app.modules.agents.approvals import router as approvals_router
from app.modules.ai import assignment_router as ai_assignments
from app.modules.ai import budget_router as ai_budgets
from app.modules.ai import router as ai
from app.modules.ai import usage_router as ai_usage
from app.modules.assistant import router as assistant
from app.modules.audit.router import router as audit_router
from app.modules.auth.deps import csrf_guard
from app.modules.auth.photo_router import router as own_photo_router
from app.modules.auth.router import router as auth_router
from app.modules.auth.sessions_router import router as own_sessions_router
from app.modules.auth.write_limits import COUNTED
from app.modules.automations import router as automations_router
from app.modules.backup_drive.router import router as backup_drive_router
from app.modules.backups.router import router as backups_router
from app.modules.boards import router as boards
from app.modules.boards.extra_router import board_extras
from app.modules.calendars import availability_router as calendar_availability
from app.modules.calendars import event_router as calendar_events
from app.modules.calendars import feed_router as calendar_feeds
from app.modules.calendars import ical_router as calendar_ical
from app.modules.calendars import invitation_router as calendar_invitations
from app.modules.calendars import overlay_router as calendar_overlays
from app.modules.calendars import proposal_router as calendar_proposals
from app.modules.calendars import reminder_router as calendar_reminders
from app.modules.calendars import router as calendars
from app.modules.calendars import subscription_router as calendar_subscriptions
from app.modules.calendars.sync import admin_router as calendar_sync_admin
from app.modules.calendars.sync import router as calendar_sync
from app.modules.connectors import router as connectors
from app.modules.directory.router import router as directory_router
from app.modules.drive import account_router as drive_accounts
from app.modules.drive import admin_router as drive_admin
from app.modules.drive import app_router as drive_apps
from app.modules.drive import browse_router as drive_browse
from app.modules.drive import copy_router as drive_copy
from app.modules.drive import link_router as drive_links
from app.modules.drive import takeover_router as drive_takeover
from app.modules.favorites import router as favorites
from app.modules.groups.router import router as groups_router
from app.modules.integrations import router as integrations
from app.modules.mail import admin_router as mail_admin
from app.modules.mail import app_router as mail_apps
from app.modules.mail import draft_router as mail_drafts
from app.modules.mail import inbox_router as mail_inbox
from app.modules.mail import mailbox_router as mailboxes
from app.modules.mail import takeover_router as mail_takeover
from app.modules.maintenance.router import router as maintenance_router
from app.modules.mcp_catalog import router as mcp_catalog
from app.modules.mcp_servers import router as mcp_servers
from app.modules.messaging import router as messaging
from app.modules.messaging import router_activity as messaging_activity
from app.modules.messaging import router_dms as messaging_dms
from app.modules.messaging import router_live as messaging_live
from app.modules.messaging import router_social as messaging_social
from app.modules.oauth import router as oauth
from app.modules.obsidian import connection_router as obsidian_connections
from app.modules.obsidian import plugin_router as obsidian_plugin
from app.modules.obsidian import vault_router as obsidian_vault
from app.modules.oidc import admin_router as oidc_admin
from app.modules.oidc.router import router as oidc_router
from app.modules.page_watch import router as page_watch
from app.modules.people.router import router as people_router
from app.modules.proposals import router as proposals
from app.modules.search.index_router import embedding_index
from app.modules.search.router import router as search_router
from app.modules.setup import router as setup
from app.modules.skills import assignment_router as skill_assignments
from app.modules.skills import library_router as skill_library
from app.modules.skills import proposal_router as skill_proposals
from app.modules.skills import router as skills
from app.modules.skills import transfer_router as skill_transfer
from app.modules.spaces.router import router as spaces_router
from app.modules.system_info.router import router as system_info_router
from app.modules.tags.router import router as tags_router
from app.modules.teams.router import router as teams_router
from app.modules.tickets import link_router as ticket_links
from app.modules.tickets import my_board_router as my_board
from app.modules.tickets import place_router as ticket_places
from app.modules.tickets import router as tickets
from app.modules.tickets import sprint_router as ticket_sprints
from app.modules.tickets import status_router as ticket_statuses
from app.modules.tickets import view_router as ticket_views
from app.modules.tokens import router as tokens_router
from app.modules.totp.router import router as totp_router
from app.modules.users.router import router as users_router
from app.modules.wiki import router as wiki
from app.modules.wiki.attachments_router import attachments, page_attachments
from app.modules.wiki.conversion_router import conversions as attachment_conversions
from app.modules.wiki.space_files_router import space_files
from app.modules.wiki.transfer_router import page_export, space_transfer
from app.modules.wiki.versions_router import page_versions
from app.modules.wiki_care.router import router as wiki_care_router


def api_router() -> APIRouter:
    """Everything under /api; unsafe methods need the CSRF header. Writes to content
    count towards the person's write limit (`COUNTED`, `write_limits.py`)."""
    api = APIRouter(prefix="/api", dependencies=[Depends(csrf_guard)])
    api.include_router(maintenance_router)
    api.include_router(setup.status_router)
    api.include_router(setup.router)
    api.include_router(auth_router)
    api.include_router(own_photo_router, dependencies=COUNTED)
    api.include_router(own_sessions_router)
    api.include_router(totp_router)
    api.include_router(oidc_router)
    api.include_router(oidc_admin.providers)
    api.include_router(users_router)
    api.include_router(oidc_admin.user_identities)
    api.include_router(groups_router)
    api.include_router(teams_router)
    api.include_router(spaces_router)
    api.include_router(wiki.space_pages, dependencies=COUNTED)
    api.include_router(wiki.pages, dependencies=COUNTED)
    api.include_router(wiki.space_trash, dependencies=COUNTED)
    api.include_router(page_versions, dependencies=COUNTED)
    api.include_router(proposals.space_proposals, dependencies=COUNTED)
    api.include_router(proposals.proposals, dependencies=COUNTED)
    api.include_router(page_attachments, dependencies=COUNTED)
    api.include_router(space_files, dependencies=COUNTED)
    api.include_router(wiki_care_router)
    api.include_router(attachments, dependencies=COUNTED)
    api.include_router(attachment_conversions, dependencies=COUNTED)
    api.include_router(space_transfer, dependencies=COUNTED)
    api.include_router(page_export)
    api.include_router(tags_router, dependencies=COUNTED)
    api.include_router(messaging.space_channels, dependencies=COUNTED)
    api.include_router(messaging.channels, dependencies=COUNTED)
    api.include_router(messaging_social.unread)  # before /conversations/{conversation_id}
    api.include_router(messaging.conversations, dependencies=COUNTED)
    api.include_router(messaging.messages, dependencies=COUNTED)
    api.include_router(messaging.page_threads, dependencies=COUNTED)
    api.include_router(tickets.ticket_threads, dependencies=COUNTED)
    api.include_router(messaging_social.reads)
    api.include_router(messaging_social.reactions, dependencies=COUNTED)
    api.include_router(messaging_activity.activity)
    api.include_router(messaging_dms.dms, dependencies=COUNTED)
    api.include_router(messaging_dms.dm_inspect)
    api.include_router(messaging_live.live)
    api.include_router(tickets.space_tickets, dependencies=COUNTED)
    api.include_router(ticket_views.ticket_counts)  # before /tickets/{number}
    api.include_router(my_board.my_board)  # before /tickets/{number}
    api.include_router(my_board.ticket_moves, dependencies=COUNTED)
    api.include_router(ticket_views.space_views)
    api.include_router(ticket_places.column_orders, dependencies=COUNTED)
    api.include_router(ticket_places.ticket_places, dependencies=COUNTED)
    api.include_router(tickets.tickets, dependencies=COUNTED)
    api.include_router(ticket_links.ticket_pages, dependencies=COUNTED)
    api.include_router(ticket_links.page_tickets, dependencies=COUNTED)
    api.include_router(ticket_statuses.space_statuses)
    api.include_router(ticket_statuses.statuses)
    api.include_router(ticket_sprints.space_sprints, dependencies=COUNTED)
    api.include_router(ticket_sprints.sprints, dependencies=COUNTED)
    api.include_router(calendars.calendars, dependencies=COUNTED)
    api.include_router(calendars.space_calendars, dependencies=COUNTED)
    api.include_router(calendars.calendar_settings)
    api.include_router(integrations.integration_settings)
    api.include_router(boards.space_boards, dependencies=COUNTED)
    api.include_router(boards.all_boards)
    api.include_router(boards.boards, dependencies=COUNTED)
    api.include_router(board_extras, dependencies=COUNTED)
    api.include_router(boards.board_settings)
    api.include_router(favorites.favorites, dependencies=COUNTED)
    api.include_router(favorites.quick_access)
    api.include_router(page_watch.page_watch, dependencies=COUNTED)
    api.include_router(assistant.assistant, dependencies=COUNTED)
    api.include_router(assistant.assistant_settings)
    api.include_router(drive_accounts.accounts, dependencies=COUNTED)
    api.include_router(drive_accounts.space_account, dependencies=COUNTED)
    api.include_router(drive_admin.admin, dependencies=COUNTED)
    api.include_router(drive_apps.apps, dependencies=COUNTED)
    api.include_router(drive_apps.admin_apps, dependencies=COUNTED)
    api.include_router(drive_links.page_links, dependencies=COUNTED)
    api.include_router(drive_links.ticket_links, dependencies=COUNTED)
    api.include_router(drive_links.space_links, dependencies=COUNTED)
    api.include_router(drive_links.links, dependencies=COUNTED)
    api.include_router(drive_browse.browse, dependencies=COUNTED)
    api.include_router(drive_takeover.takeover, dependencies=COUNTED)
    api.include_router(drive_copy.copies, dependencies=COUNTED)
    api.include_router(mailboxes.mailboxes, dependencies=COUNTED)
    api.include_router(mailboxes.space_mailboxes, dependencies=COUNTED)
    api.include_router(mail_admin.admin, dependencies=COUNTED)
    api.include_router(mail_apps.apps, dependencies=COUNTED)
    api.include_router(mail_apps.admin_apps, dependencies=COUNTED)
    api.include_router(mail_inbox.inbox, dependencies=COUNTED)
    api.include_router(mail_drafts.mailbox_drafts, dependencies=COUNTED)
    api.include_router(mail_drafts.drafts, dependencies=COUNTED)
    api.include_router(mail_takeover.mailbox_takeover, dependencies=COUNTED)
    api.include_router(mail_takeover.ticket_refs, dependencies=COUNTED)
    api.include_router(calendar_ical.calendar_transfer, dependencies=COUNTED)
    api.include_router(calendar_events.calendar_events, dependencies=COUNTED)
    api.include_router(calendar_events.window)
    api.include_router(calendar_ical.event_export)  # before /events/{event_id}
    api.include_router(calendar_events.events, dependencies=COUNTED)
    api.include_router(calendar_invitations.invitations, dependencies=COUNTED)
    api.include_router(calendar_reminders.reminders, dependencies=COUNTED)
    api.include_router(calendar_overlays.overlays)
    api.include_router(calendar_feeds.feeds, dependencies=COUNTED)
    # A feed's fetch: HTTP Basic with the feed's token, no session (plan M10 task 8a).
    api.include_router(calendar_feeds.feed_fetch)
    api.include_router(obsidian_connections.router, dependencies=COUNTED)
    api.include_router(obsidian_plugin.router)
    # The vault of a connected Obsidian: the connection's key, no session; its own limit
    # per key counts instead of the person's writes (`obsidian/auth.py`).
    api.include_router(obsidian_vault.router)
    api.include_router(calendar_availability.availability)
    api.include_router(calendar_subscriptions.space_subscriptions, dependencies=COUNTED)
    api.include_router(calendar_subscriptions.subscriptions, dependencies=COUNTED)
    api.include_router(calendar_sync.accounts, dependencies=COUNTED)
    api.include_router(calendar_sync.links, dependencies=COUNTED)
    api.include_router(calendar_sync.conflicts, dependencies=COUNTED)
    api.include_router(calendar_proposals.proposals, dependencies=COUNTED)
    api.include_router(calendar_sync.apps)
    api.include_router(calendar_sync_admin.admin, dependencies=COUNTED)
    api.include_router(search_router)
    api.include_router(directory_router)
    api.include_router(people_router)
    api.include_router(audit_router)
    api.include_router(ai.connections)
    api.include_router(connectors.shared)
    api.include_router(connectors.personal)
    api.include_router(mcp_servers.servers)
    api.include_router(mcp_servers.personal)
    api.include_router(mcp_catalog.router)
    api.include_router(oauth.clients)
    api.include_router(oauth.callback)
    api.include_router(ai_assignments.assignments)
    api.include_router(ai_usage.usage)
    api.include_router(ai_budgets.budgets)
    api.include_router(embedding_index)
    api.include_router(tokens_router.mcp_admin)
    api.include_router(tokens_router.tokens)
    api.include_router(tokens_router.agent_tokens)
    api.include_router(agents_router.agents)
    api.include_router(run_router.agent_runs)
    api.include_router(run_router.runs)
    api.include_router(fresh_start_router.fresh_start, dependencies=COUNTED)
    api.include_router(agent_spaces.agent_spaces)
    api.include_router(approvals_router.approvals)
    api.include_router(approvals_router.questions)
    api.include_router(automations_router.automations)
    api.include_router(automations_router.agent_automations)
    api.include_router(automations_router.space_automations)
    api.include_router(
        skill_transfer.skill_transfer, dependencies=COUNTED
    )  # before /skills/{skill_id}
    api.include_router(skills.skills, dependencies=COUNTED)
    api.include_router(skill_library.skill_library, dependencies=COUNTED)
    api.include_router(skill_assignments.agent_skills)
    api.include_router(skill_proposals.skill_proposals, dependencies=COUNTED)
    api.include_router(backup_drive_router, dependencies=COUNTED)
    api.include_router(backups_router)
    api.include_router(demo_router)
    api.include_router(system_info_router)  # a read, not counted
    return api

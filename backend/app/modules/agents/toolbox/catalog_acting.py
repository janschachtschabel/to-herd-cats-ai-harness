"""The catalog's other tools (`catalog.py`): asking, handing in, proposing and
writing, each with its level and effect, in the order a run offers them."""

from app.core.permissions import Action
from app.modules.agents.toolbox import (
    asking_agents,
    board_suggesting,
    calendar_write_args,
    calendar_writing,
    conversation,
    mail_send_tool,
    mail_writing,
    memory_tools,
    message_tools,
    questions,
    skill_tools,
    ticket_tools,
    wiki_creating,
    wiki_tools,
)
from app.modules.agents.toolbox.base import Effect, Grant, OutsideTool, ToolSpec
from app.modules.agents.toolbox.drive_tools import outside_only

READ = Effect.READ
PROPOSE = Effect.PROPOSE
WRITE = Effect.WRITE

ACTING: tuple[ToolSpec, ...] = (
    ToolSpec(
        "ask_user",
        "Ask the person you work for a question you cannot answer yourself, and wait "
        "for the answer (it may take a while). Ask only what you need to go on.",
        questions.AskUserArgs,
        questions.ask_user,
        1,
        READ,
    ),
    ToolSpec(
        "submit_result",
        "Hand in your result: its text becomes your answer and ends your work. Call it "
        "alone, as your last step.",
        conversation.SubmitResultArgs,
        conversation.submit_result,
        1,
        READ,
    ),
    ToolSpec(
        "propose_page_change",
        "Propose new content for a wiki page (by its id): your full Markdown and a short "
        "reason. A moderator accepts or rejects it.",
        wiki_tools.ProposePageChangeArgs,
        wiki_tools.propose_page_change,
        2,
        PROPOSE,
        wiki_tools.page_subjects,
        Action.PAGE_EDIT,
    ),
    ToolSpec(
        "propose_new_page",
        "Propose a new wiki page in a space (under parent_id, or at the top): title, "
        "Markdown and a short reason. A moderator accepts or rejects it.",
        wiki_tools.ProposeNewPageArgs,
        wiki_tools.propose_new_page,
        2,
        PROPOSE,
        wiki_tools.new_page_subjects,
        Action.PAGE_EDIT,
    ),
    ToolSpec(
        "propose_skill",
        "Propose a skill: kind=change for one of your listed skills (by its name), "
        "kind=new for a new one (name, and space_id; none: for the whole organisation). "
        "Give the full description, the full Markdown text and a short reason. A "
        "moderator accepts or rejects it.",
        skill_tools.ProposeSkillArgs,
        skill_tools.propose_skill,
        2,
        PROPOSE,
        skill_tools.propose_subjects,
        Action.PAGE_EDIT,
    ),
    ToolSpec(
        "propose_event",
        "Propose an event to the person you work for, in a calendar you can list (by its "
        "id): title, times (starts_at and ends_at with offset, or all_day with first_day "
        "and last_day), optionally a description, place, rule and people or agents of "
        "the system to invite (type and id). She alone sees it and accepts or rejects it.",
        calendar_write_args.ProposeEventArgs,
        calendar_writing.propose_event,
        2,
        PROPOSE,
        calendar_writing.calendar_subjects,
        Action.CALENDAR_READ,
    ),
    ToolSpec(
        "draft_mail",
        "Write a draft mail (nothing is sent): in a mailbox by its id, or as a reply to a "
        "ticket made of a mail (reply_to_ticket: its key; the mailbox is the mail's), or "
        "answering a mail you read (in_reply_to: its message_id). Without either you get "
        "the mailboxes you may write to. Returns the draft's id.",
        mail_writing.DraftMailArgs,
        mail_writing.draft_mail,
        2,
        PROPOSE,
        mail_writing.draft_subjects,
        Action.MAIL_SEND,
    ),
    ToolSpec(
        "update_memory",
        "Replace your memory page in a space (by its id) with new Markdown: notes for "
        "your later work there, at most 8,000 characters, always the whole text (your "
        "memory as it is now is in your instructions). People can read and correct it. "
        "From a direct conversation alone with the person, only into a space nobody "
        "else reads.",
        memory_tools.UpdateMemoryArgs,
        memory_tools.update_memory,
        2,
        WRITE,
        memory_tools.memory_subjects,
        Action.PAGE_EDIT,
    ),
    ToolSpec(
        "comment_ticket",
        "Comment on a ticket (by its key, such as HC-12) in its thread.",
        ticket_tools.CommentTicketArgs,
        ticket_tools.comment_ticket,
        2,
        WRITE,
        ticket_tools.ticket_subjects,
        Action.CHANNEL_POST,
    ),
    ToolSpec(
        "set_ticket_status",
        "Set a ticket's status (by its key) to one of its space's statuses, by name. You "
        "may set statuses up to review; done and cancelled are set by people.",
        ticket_tools.SetTicketStatusArgs,
        ticket_tools.set_ticket_status,
        2,
        WRITE,
        ticket_tools.ticket_subjects,
        Action.TICKET_EDIT,
    ),
    ToolSpec(
        "create_ticket",
        "Create a ticket in a space: title, Markdown description, kind, priority and "
        "optionally a parent ticket's key. Returns its key.",
        ticket_tools.CreateTicketArgs,
        ticket_tools.create_ticket,
        2,
        WRITE,
        ticket_tools.create_subjects,
        Action.TICKET_CREATE,
    ),
    ToolSpec(
        "suggest_board_notes",
        "Put 1 to 20 short notes on a whiteboard (by its id) as suggestions that people "
        "take over or dismiss: in a frame (frame_id), each note joined to something there "
        "(connect_to), or beside what is there. What is on the board is never changed.",
        board_suggesting.SuggestNotesArgs,
        board_suggesting.suggest_board_notes,
        2,
        WRITE,
        board_suggesting.suggest_subjects,
        Action.BOARD_EDIT,
    ),
    ToolSpec(
        "link_ticket_page",
        "Link a wiki page (by its id) to a ticket (by its key).",
        ticket_tools.LinkTicketPageArgs,
        ticket_tools.link_ticket_page,
        2,
        WRITE,
        ticket_tools.link_subjects,
        Action.TICKET_EDIT,
    ),
    ToolSpec(
        "update_page",
        "Change a wiki page's content directly (only where the space allows it). First "
        "call without token: you get the diff and a token. Then call again with the same "
        "content, reason and that token to save.",
        wiki_tools.UpdatePageArgs,
        wiki_tools.update_page,
        3,
        WRITE,
        wiki_tools.update_subjects,
        Action.PAGE_EDIT,
    ),
    ToolSpec(
        "create_page",
        "Write a new wiki page in a space (under parent_id, or at the top) and publish it "
        "at once (only where the space allows it): title and Markdown.",
        wiki_creating.CreatePageArgs,
        wiki_creating.create_page,
        3,
        WRITE,
        wiki_creating.create_subjects,
        Action.PAGE_CREATE,
    ),
    ToolSpec(
        "assign_ticket",
        "Assign a ticket (by its key) to a person or an agent (type and id), with the "
        "reason for the handover, which is posted in the ticket's thread.",
        ticket_tools.AssignTicketArgs,
        ticket_tools.assign_ticket,
        3,
        WRITE,
        ticket_tools.ticket_subjects,
        action_of=ticket_tools.assign_action,
    ),
    ToolSpec(
        "post_message",
        "Post a message in the conversation you answer in (reply_to: a message id), or "
        "in a channel of a space you belong to.",
        message_tools.PostMessageArgs,
        message_tools.post_message,
        3,
        WRITE,
        message_tools.post_subjects,
        Action.CHANNEL_POST,
    ),
    ToolSpec(
        "create_event",
        "Create an event directly in a calendar (by its id), as propose_event names it; "
        "only where the space lets agents write directly (elsewhere propose it). Invite "
        "only people and agents of the system (type and id).",
        calendar_write_args.CreateEventArgs,
        calendar_writing.create_event,
        3,
        WRITE,
        calendar_writing.calendar_subjects,
        Action.CALENDAR_WRITE,
    ),
    ToolSpec(
        "update_event",
        "Change an event (by its id) at the version you read (read_event): only the "
        "fields that change; scope all, this or following with the occurrence's "
        "recurrence id for one of a series (an occurrence with an override of its own "
        "by the override's id); attendees, if given, is the whole list of people and "
        "agents of the system for what the scope names.",
        calendar_write_args.UpdateEventArgs,
        calendar_writing.update_event,
        3,
        WRITE,
        calendar_writing.event_subjects,
        Action.CALENDAR_WRITE,
    ),
    ToolSpec(
        "invite_external",
        "Invite addresses outside the system to an event (by its id, at the version you "
        "read) in the person's calendar linked both ways with Google, which sends the "
        "invitations. Always waits for the person's release.",
        calendar_write_args.InviteExternalArgs,
        calendar_writing.invite_external,
        4,
        WRITE,
        calendar_writing.event_subjects,
        Action.CALENDAR_WRITE,
        floor=Grant.CONFIRM,
    ),
    ToolSpec(
        "send_mail",
        "Send a draft mail (by its id, as draft_mail returned it) from its mailbox. "
        "Waits for the person's release of exactly that draft (changed since, it is not "
        "sent), unless the mailbox is open to you for sending without asking.",
        mail_send_tool.SendMailArgs,
        outside_only,
        4,
        WRITE,
        mail_send_tool.send_subjects,
        Action.MAIL_SEND,
        floor=Grant.CONFIRM,
        outside=OutsideTool(
            mail_send_tool.prepare_send,
            mail_send_tool.call_send,
            mail_send_tool.record_send,
            sends_words=True,
            family=mail_send_tool.FAMILY,
            limit=mail_send_tool.sends_limit,
            begin=mail_send_tool.begin_send,
            unasked=mail_send_tool.may_go_unasked,
            unknown=mail_send_tool.UNKNOWN,
            exhausted=mail_send_tool.EXHAUSTED,
            settle=mail_send_tool.settle_send,
            settled=mail_send_tool.settled_send,
        ),
    ),
    ToolSpec(
        "list_agents",
        "List the AI members of the organisation the person may ask (ask_agent), with id, "
        "name and introduction.",
        asking_agents.ListAgentsArgs,
        asking_agents.list_agents,
        1,
        explicit=True,
    ),
    ToolSpec(
        "ask_agent",
        "Ask an AI member (id from list_agents) and wait for its answer. The question and "
        "the answer also stand in the person's direct messages with it. Use it when the "
        "person asks for it, or when an agent's introduction names just what is needed.",
        asking_agents.AskAgentArgs,
        asking_agents.ask_agent,
        2,
        WRITE,
        explicit=True,
        under_way=asking_agents.under_way,
    ),
)

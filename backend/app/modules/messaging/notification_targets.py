"""The notification's target check (`notification_models.Notification`): which one
thing a notification names. Each release that adds a target wraps the condition before
it ("<new> IS NULL AND (<before>)" or the new target alone), so every row valid before
stays valid (the migrations replace the check with `contract_of`)."""

_TARGET_BEFORE_ACCOUNTS = (
    "(message_id IS NOT NULL AND conversation_id IS NOT NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NOT NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NOT NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NOT NULL AND automation_id IS NULL)"
    " OR (message_id IS NULL AND conversation_id IS NULL AND proposal_id IS NULL"
    " AND skill_proposal_id IS NULL AND space_id IS NULL AND automation_id IS NOT NULL)"
)
_TARGET_BEFORE_EVENTS = (
    f"(account_id IS NULL AND ({_TARGET_BEFORE_ACCOUNTS}))"
    " OR (account_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL)"
)
_TARGET_BEFORE_SUBSCRIPTIONS = (
    f"(calendar_event_id IS NULL AND ({_TARGET_BEFORE_EVENTS}))"
    " OR (calendar_event_id IS NOT NULL AND message_id IS NULL AND conversation_id IS NULL"
    " AND proposal_id IS NULL AND skill_proposal_id IS NULL AND space_id IS NULL"
    " AND automation_id IS NULL AND account_id IS NULL)"
)
_TARGET_BEFORE_SYNC = (
    f"(calendar_subscription_id IS NULL AND ({_TARGET_BEFORE_SUBSCRIPTIONS}))"
    " OR (calendar_subscription_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL)"
)
_TARGET_BEFORE_PROPOSALS = (
    f"(calendar_account_id IS NULL AND ({_TARGET_BEFORE_SYNC}))"
    " OR (calendar_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL)"
)
_TARGET_BEFORE_DRIVE = (
    f"(event_proposal_id IS NULL AND ({_TARGET_BEFORE_PROPOSALS}))"
    " OR (event_proposal_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL)"
)
_TARGET_BEFORE_MAIL = (
    f"(drive_account_id IS NULL AND ({_TARGET_BEFORE_DRIVE}))"
    " OR (drive_account_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL)"
)
_TARGET_BEFORE_WATCHES = (
    f"(mailbox_id IS NULL AND ({_TARGET_BEFORE_MAIL}))"
    " OR (mailbox_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL"
    " AND drive_account_id IS NULL)"
)
TARGET = (
    f"(page_id IS NULL AND ({_TARGET_BEFORE_WATCHES}))"
    " OR (page_id IS NOT NULL AND message_id IS NULL"
    " AND conversation_id IS NULL AND proposal_id IS NULL AND skill_proposal_id IS NULL"
    " AND space_id IS NULL AND automation_id IS NULL AND account_id IS NULL"
    " AND calendar_event_id IS NULL AND calendar_subscription_id IS NULL"
    " AND calendar_account_id IS NULL AND event_proposal_id IS NULL"
    " AND drive_account_id IS NULL AND mailbox_id IS NULL)"
)

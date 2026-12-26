"""The fixed words the backend writes as values of an audit entry's details have words in
the administration: the frontend's `features/admin/audit/values.ts` lists them per detail,
and its own test demands a de and an en word for each. Here the list is held to the
enumerations the values come from, so a new member needs its word."""

import re
from enum import StrEnum
from pathlib import Path

import pytest

from app.demo.models import DemoAgents
from app.demo.runner import UI_PARTS
from app.modules.agents.models import AgentKind, AgentStatus
from app.modules.agents.toolbox.base import Grant
from app.modules.ai.models import BudgetScope, ConnectionKind
from app.modules.ai.models import Purpose as ModelPurpose
from app.modules.assistant.areas import Mode
from app.modules.automations.models import AutomationKind, AutomationState, FiringOutcome
from app.modules.backups.models import BackupTrigger
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.models import CalendarColor
from app.modules.calendars.sync.states import LinkMode, LinkStatus, Provider
from app.modules.connectors.models import AuthKind, ConnectorScope, Purpose
from app.modules.drive.models import Ownership
from app.modules.drive.models import PauseCode as DrivePause
from app.modules.mail.draft_models import DraftState
from app.modules.mail.models import MailboxKind
from app.modules.mail.models import PauseCode as MailPause
from app.modules.maintenance.models import MaintenanceReason
from app.modules.mcp_servers.models import Classification, ConnectorUse
from app.modules.mcp_tools.models import Outcome
from app.modules.oauth.models import TokenAuth
from app.modules.oidc.models import ProviderKind
from app.modules.skills.models import SkillState
from app.modules.spaces.models import SpaceKind
from app.modules.tickets.models import StatusCategory
from app.modules.tickets.sprints import MoveOpenTo
from app.modules.tokens.models import TokenKind, TokenMode
from app.modules.wiki.conversion_models import ConversionState

VALUES = (
    Path(__file__).resolve().parents[2] / "frontend/src/features/admin/audit/values.ts"
).read_text()

WRITTEN: dict[str, tuple[type[StrEnum], ...]] = {
    "agents": (DemoAgents,),
    "areas": (Mode,),
    "auth_kind": (AuthKind,),
    "category": (StatusCategory,),
    "classification": (Classification,),
    "color": (CalendarColor,),
    "connector_scope": (ConnectorUse,),
    "kind": (
        AgentKind,
        AutomationKind,
        ConnectionKind,
        MailboxKind,
        ProviderKind,
        SpaceKind,
        TokenKind,
    ),
    "mode": (LinkMode, TokenMode),
    "move_open_to": (MoveOpenTo,),
    "outcome": (FiringOutcome, Outcome),
    "ownership": (Ownership,),
    "provider": (Provider,),
    "purpose": (Purpose, ModelPurpose),
    "reason": (DrivePause, MailPause, MaintenanceReason),
    "scope": (BudgetScope, ConnectorScope, Scope),
    "state": (AutomationState, ConversionState, DraftState, LinkStatus, SkillState),
    "status": (AgentStatus,),
    "token_auth": (TokenAuth,),
    "tools": (Grant,),
    "via": (BackupTrigger,),
}


def _listed(detail: str) -> set[str]:
    found = re.search(rf"^  {detail}: \[(.*?)\]", VALUES, re.M | re.S)
    return set(re.findall(r"'([a-z0-9_]+)'", found.group(1))) if found else set()


@pytest.mark.parametrize("detail", sorted(WRITTEN))
def test_every_fixed_value_of_a_detail_has_a_word(detail: str) -> None:
    written = {member.value for enum in WRITTEN[detail] for member in enum}
    assert sorted(written - _listed(detail)) == []


def test_every_step_of_loading_the_demo_has_a_word() -> None:
    assert sorted({"backup", "people", *UI_PARTS} - _listed("step")) == []

"""„Als Seite anlegen“ (plan M5 rest, decision 8, review focus 4 and 5, task 4): `POST
/api/attachments/{id}/page` makes a draft of a converted file's text in a space where
she makes pages, titled by `title` or the file's name without its extension, locked
for AI when the file or its page is; an import's version (no mention, no event), the
file staying where it is; audited by ids and the lock alone."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.core.permissions import SpaceRole
from app.modules.audit.models import AuditLog
from app.modules.messaging.notification_models import Notification
from app.modules.wiki.conversion_pages import cleaned_title
from app.modules.wiki.models import Attachment, Page, PageVersion
from app.modules.wiki.repository import PageRepository
from tests.factories_conversion import converted, uploaded
from tests.factories_wiki import Wiki, new_page, publish

TEXT = "| Name | Preis |\n| --- | --- |\n| Apfel | 3 |\n"


async def _file(
    wiki: Wiki, session: AsyncSession, name: str = "bericht 2026.final.csv", text: str = TEXT
) -> tuple[dict[str, Any], dict[str, Any]]:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Quelle"))
    body = await uploaded(wiki.editor, page, name, b"Name,Preis\nApfel,3\n")
    await converted(session, body["id"], text, truncated=True)
    return page, body


async def _as_page(wiki: Wiki, body: dict[str, Any], **fields: Any) -> Any:
    json = {"space_id": wiki.space_id, **fields}
    return await wiki.editor.post(f"/api/attachments/{body['id']}/page", json=json)


async def test_a_file_becomes_a_draft_named_by_the_file(wiki: Wiki, session: AsyncSession) -> None:
    source, body = await _file(wiki, session)
    r = await _as_page(wiki, body, parent_id=source["id"])
    assert r.status_code == 201, r.text
    made = r.json()
    assert made["truncated"] is True
    page = made["page"]
    assert (page["title"], page["status"], page["parent_id"], page["no_ai"]) == (
        "bericht 2026.final",
        "draft",
        source["id"],
        False,
    )
    assert page["content_md"] == TEXT
    version = await session.scalar(
        select(PageVersion).where(PageVersion.page_id == uuid.UUID(page["id"]))
    )
    assert version is not None and version.source == "import"
    # The file stays where it is.
    listed = (await wiki.editor.get(f"/api/pages/{source['id']}/attachments")).json()
    assert [a["id"] for a in listed["items"]] == [body["id"]]


async def test_a_given_title_wins_and_a_blank_one_is_refused(
    wiki: Wiki, session: AsyncSession
) -> None:
    _, body = await _file(wiki, session)
    r = await _as_page(wiki, body, title="  Preise  ")
    assert r.status_code == 201 and r.json()["page"]["title"] == "Preise"
    blank = await _as_page(wiki, body, title=" \u200f ")
    assert blank.status_code == 422 and blank.json()["error"]["code"] == "attachment.title_invalid"


@pytest.mark.parametrize(("name", "title"), [("notiz.md", "notiz"), ("a.b.txt", "a.b")])
async def test_the_title_drops_only_the_last_extension(
    wiki: Wiki, session: AsyncSession, name: str, title: str
) -> None:
    _, body = await _file(wiki, session, name=name)
    r = await _as_page(wiki, body)
    assert r.status_code == 201 and r.json()["page"]["title"] == title


@pytest.mark.parametrize(
    ("raw", "title"),
    [
        (
            "\U0001f468\u200d\U0001f469\u200d\U0001f467 Familie",
            "\U0001f468\u200d\U0001f469\u200d\U0001f467 Familie",
        ),
        (
            "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",
            "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",
        ),
        ("\u2764\ufe0f Liebe", "\u2764\ufe0f Liebe"),
        ("\U0001fae9 neu", "\U0001fae9 neu"),  # beyond Python's Unicode data: kept
        ("a\u202eb\u2066c\u2069\u200ed\u200f\u061ce", "abcde"),
        ("eins\u2028zwei\u2029drei\x00vier\x85fünf\tsechs", "eins zwei drei vier fünf sechs"),
    ],
)
def test_the_title_drops_only_controls_bidi_marks_and_separators(raw: str, title: str) -> None:
    """Review M5 RA4-2: joiners, non-joiners, variation selectors and new emoji stay."""
    assert cleaned_title(raw) == title


async def test_a_family_emoji_file_keeps_its_name(wiki: Wiki, session: AsyncSession) -> None:
    family = "\U0001f468\u200d\U0001f469\u200d\U0001f467"
    _, body = await _file(wiki, session, name=f"{family}.md")
    r = await _as_page(wiki, body)
    assert r.status_code == 201 and r.json()["page"]["title"] == family


async def test_two_calls_make_two_pages(wiki: Wiki, session: AsyncSession) -> None:
    _, body = await _file(wiki, session)
    first = (await _as_page(wiki, body)).json()["page"]
    second = (await _as_page(wiki, body)).json()["page"]
    assert first["id"] != second["id"] and first["slug"] != second["slug"]


async def test_only_a_done_file_becomes_a_page(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Quelle")
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    r = await _as_page(wiki, body)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "attachment.not_converted"
    assert r.json()["error"]["details"] == {"state": "queued"}
    image = await uploaded(wiki.editor, page, "a.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
    r = await _as_page(wiki, image)
    assert r.status_code == 404 and r.json()["error"]["code"] == "attachment.not_convertible"


async def test_the_target_space_is_judged_before_the_text(
    wiki: Wiki, session: AsyncSession, make_space: Any
) -> None:
    _, body = await _file(wiki, session)
    elsewhere = await make_space("team", "Fremd")
    r = await _as_page(wiki, body, space_id=str(elsewhere.id))
    assert r.status_code == 404 and r.json()["error"]["code"] == "space.not_found"
    # A viewer reads the file but makes no page in the space.
    r = await wiki.viewer.post(
        f"/api/attachments/{body['id']}/page", json={"space_id": wiki.space_id}
    )
    assert r.status_code == 403 and r.json()["error"]["code"] == "auth.permission_denied"
    # Not yet converted, but the target refused first.
    page = await new_page(wiki.editor, wiki.space_id, "Andere")
    queued = await uploaded(wiki.editor, page, "b.txt", b"zwei\n")
    r = await _as_page(wiki, queued, space_id=str(elsewhere.id))
    assert r.status_code == 404 and r.json()["error"]["code"] == "space.not_found"


@pytest.mark.parametrize("lock", ["attachment", "page"])
async def test_a_lock_follows_the_text(wiki: Wiki, session: AsyncSession, lock: str) -> None:
    source, body = await _file(wiki, session)
    if lock == "attachment":
        url, version = f"/api/attachments/{body['id']}/ai-lock", body["version"]
    else:
        url, version = f"/api/pages/{source['id']}/ai-lock", source["version"]
    r = await wiki.moderator.put(url, json={"no_ai": True, "version": version})
    assert r.status_code == 200, r.text
    made = await _as_page(wiki, body)
    assert made.status_code == 201 and made.json()["page"]["no_ai"] is True
    audit = await session.scalar(select(AuditLog).where(AuditLog.action == "attachment.taken_over"))
    assert audit is not None and audit.details["no_ai"] is True


async def test_a_file_of_a_space_closed_to_ai_becomes_a_locked_page(
    wiki: Wiki, session: AsyncSession, make_space: Any
) -> None:
    """Review M5 RA4-4: fail closed; a file AI may not read because its space's policy
    is `none` stays unread by AI as a page in a space open to AI."""
    _, body = await _file(wiki, session)
    path = f"/api/spaces/{wiki.space_id}"
    space = (await wiki.admin.get(path)).json()
    r = await wiki.admin.patch(path, json={"ai_policy": "none", "version": space["version"]})
    assert r.status_code == 200, r.text
    target = await make_space("team", "Offen", members=[(wiki.users["editor"], SpaceRole.EDITOR)])
    made = await _as_page(wiki, body, space_id=str(target.id))
    assert made.status_code == 201, made.text
    assert made.json()["page"]["no_ai"] is True


async def test_a_lock_set_while_waiting_for_the_tree_is_carried(
    wiki: Wiki, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review M5 RA4-5: the lock is read after the target's tree lock, so a lock that
    commits while she waits for it (here: set right as the wait ends) is carried."""
    _, body = await _file(wiki, session)
    waited = PageRepository.lock_tree

    async def lock_while_waiting(repo: PageRepository, space_id: uuid.UUID) -> None:
        await waited(repo, space_id)
        await session.execute(
            update(Attachment).where(Attachment.id == uuid.UUID(body["id"])).values(no_ai=True)
        )

    monkeypatch.setattr(PageRepository, "lock_tree", lock_while_waiting)
    made = await _as_page(wiki, body)
    assert made.status_code == 201, made.text
    assert made.json()["page"]["no_ai"] is True


async def test_mentions_in_the_file_tell_nobody(wiki: Wiki, session: AsyncSession) -> None:
    viewer = wiki.users["viewer"]
    text = f"Hallo @{viewer.email} und @[{viewer.name}](user:{viewer.id}), siehe HC-1\n"
    _, body = await _file(wiki, session, name="hinweis.md", text=text)
    before = set(await session.scalars(select(EventOutbox.id)))
    told = set(await session.scalars(select(Notification.id)))
    r = await _as_page(wiki, body)
    assert r.status_code == 201, r.text
    events = (await session.scalars(select(EventOutbox).where(EventOutbox.id.not_in(before)))).all()
    assert [e.type for e in events] == []
    assert set(await session.scalars(select(Notification.id))) == told


async def test_the_audit_names_ids_and_the_lock(wiki: Wiki, session: AsyncSession) -> None:
    _, body = await _file(wiki, session)
    made = (await _as_page(wiki, body)).json()["page"]
    audit = await session.scalar(select(AuditLog).where(AuditLog.action == "attachment.taken_over"))
    assert audit is not None
    assert (audit.target_type, str(audit.target_id)) == ("attachment", body["id"])
    assert audit.details == {"page_id": made["id"], "space_id": wiki.space_id, "no_ai": False}
    row = await session.get(Page, uuid.UUID(made["id"]))
    assert row is not None and row.space_id == wiki.space.id

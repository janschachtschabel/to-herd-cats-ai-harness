import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.core.pagination import Page
from app.core.principal import SYSTEM_ID, PrincipalType
from app.modules.messaging.models import ConversationKind, MessageKind
from app.modules.messaging.search import MessageHit
from app.modules.search.service import AnyHit, SearchHit
from app.modules.tickets.models import TicketKind, ticket_key
from app.modules.tickets.schemas import StatusRef
from app.modules.tickets.search import TicketHit
from app.modules.wiki.file_search import FileHit


class PageHitOut(BaseModel):
    """A page. `snippet` is plain text: render it as text and highlight what stands
    between `⟦` and `⟧`. `score` orders the hits (higher is better); it has no unit."""

    type: Literal["page"]
    id: uuid.UUID
    space_id: uuid.UUID
    space_name: str
    title: str
    path: str
    snippet: str
    score: float

    @classmethod
    def of(cls, hit: SearchHit) -> "PageHitOut":
        return cls(
            type="page",
            id=hit.id,
            space_id=hit.space_id,
            space_name=hit.space_name,
            title=hit.title,
            path=hit.path,
            snippet=hit.snippet,
            score=hit.score,
        )


class HitConversation(BaseModel):
    """Where a message stands. `name`: a channel's (null otherwise); `page_id`: a page
    thread's page, `ticket_number`: a ticket thread's ticket (null otherwise);
    `space_id`: null for a direct message."""

    id: uuid.UUID
    kind: ConversationKind
    name: str | None
    space_id: uuid.UUID | None
    page_id: uuid.UUID | None
    ticket_number: int | None


class HitAuthor(BaseModel):
    type: PrincipalType
    id: uuid.UUID
    name: str


class MessageHitOut(BaseModel):
    """A message (`id`); `parent_id`: the thread it is a reply in (null: top level).
    `snippet` and `score` as for pages."""

    type: Literal["message"]
    id: uuid.UUID
    parent_id: uuid.UUID | None
    conversation: HitConversation
    author: HitAuthor | None
    created_at: datetime
    snippet: str
    score: float

    @classmethod
    def of(cls, hit: MessageHit) -> "MessageHitOut":
        author = None
        if hit.kind == MessageKind.MAIL:  # the mail intake's: worded by the client (R15a-4)
            author = HitAuthor(type=PrincipalType.SYSTEM, id=SYSTEM_ID, name="system")
        elif hit.author_id is not None and hit.author_name is not None:
            author = HitAuthor(type=PrincipalType.USER, id=hit.author_id, name=hit.author_name)
        return cls(
            type="message",
            id=hit.message_id,
            parent_id=hit.parent_id,
            conversation=HitConversation(
                id=hit.conversation_id,
                kind=hit.conversation_kind,
                name=hit.conversation_name,
                space_id=hit.space_id,
                page_id=hit.page_id,
                ticket_number=hit.ticket_number,
            ),
            author=author,
            created_at=hit.created_at,
            snippet=hit.snippet,
            score=hit.score,
        )


class TicketHitOut(BaseModel):
    """A ticket (`id`; addresses use `number`, people read `key`). `snippet` (from the
    description) and `score` as for pages; input shaped like a visible ticket's key
    ranks that ticket first."""

    type: Literal["ticket"]
    id: uuid.UUID
    number: int
    key: str
    title: str
    kind: TicketKind
    status: StatusRef
    space_id: uuid.UUID
    space_name: str
    snippet: str
    score: float

    @classmethod
    def of(cls, hit: TicketHit) -> "TicketHitOut":
        status = hit.status
        return cls(
            type="ticket",
            id=hit.id,
            number=hit.number,
            key=ticket_key(hit.number),
            title=hit.title,
            kind=hit.kind,
            status=StatusRef(id=status.id, name=status.name, category=status.category),
            space_id=hit.space_id,
            space_name=hit.space_name,
            snippet=hit.snippet,
            score=hit.score,
        )


class FileHitOut(BaseModel):
    """A converted file on a page (`id`: the attachment's; it opens on `page_id`).
    Seen exactly as its page; `snippet` (from the file's text, never its name) and
    `score` as for pages."""

    type: Literal["file"]
    id: uuid.UUID
    page_id: uuid.UUID
    page_title: str
    filename: str
    space_id: uuid.UUID
    space_name: str
    snippet: str
    score: float

    @classmethod
    def of(cls, hit: FileHit) -> "FileHitOut":
        return cls(
            type="file",
            id=hit.id,
            page_id=hit.page_id,
            page_title=hit.page_title,
            filename=hit.filename,
            space_id=hit.space_id,
            space_name=hit.space_name,
            snippet=hit.snippet,
            score=hit.score,
        )


AnyHitOut = PageHitOut | MessageHitOut | TicketHitOut | FileHitOut
SearchHitOut = Annotated[AnyHitOut, Field(discriminator="type")]


class SearchResults(Page[SearchHitOut]):
    """A page of hits of every kind, told apart by `type`."""


def hit_out(hit: AnyHit) -> AnyHitOut:
    if isinstance(hit, FileHit):
        return FileHitOut.of(hit)
    if isinstance(hit, SearchHit):
        return PageHitOut.of(hit)
    if isinstance(hit, TicketHit):
        return TicketHitOut.of(hit)
    return MessageHitOut.of(hit)

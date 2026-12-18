"""m5 page search bound (plan M5 rest, review RA4-1): a page's search vector always fits.

`page.search_tsv` was generated over the whole `content_md`; PostgreSQL refuses a
full-text vector over 1 MiB (SQLSTATE 54000), which a text within a page's 200,000
characters can pass (hyphenated compounds of four-byte letters), so such a page write
answered 500. The column keeps its name, values and index but is no longer generated
(`DROP EXPRESSION`): the trigger `page_search_tsv` (function `herd_page_search_tsv`)
writes it before every insert and every change of `title` or `content_md`, with the
same expression over as much of the text as fits: the whole, else 3/4 of the
characters again and again (the bound the conversion's own column takes, review
RA3-1). The title always fits (at most 200 characters), so the vector never fails.

Backward compatible (`contract_of` the released revision): `DROP EXPRESSION` removes
nothing a reader sees; no release writes `search_tsv`, and the trigger keeps it for the
previous release's writes too. Going below re-creates the generated column (and its
index) from the stored texts, over at most `DOWN_CHARS` (100,000) characters of each
(module review M5 MA5-4: over the whole text the page this migration exists for would
stop the downgrade). A character adds at most 8 bytes of lexemes (four bytes, in a
hyphenated word once whole and once as a part), so 100,000 stay below the 1 MiB with
room; only a page beyond them is found by its beginning alone, as here.

Revision ID: c4e6a8b0d2f5
Revises: b3d5f7a9c2e4
Create Date: 2027-05-02 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c4e6a8b0d2f5"
down_revision: str | None = "b3d5f7a9c2e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
contract_of = "f9d5b3a7c1e4"

SEARCH_TSV = """
CREATE FUNCTION herd_page_search_tsv() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    chars integer := length(NEW.content_md);
BEGIN
    LOOP
        BEGIN
            NEW.search_tsv :=
                setweight(to_tsvector('german'::regconfig, NEW.title), 'A') ||
                setweight(to_tsvector('simple'::regconfig, NEW.title), 'A') ||
                setweight(to_tsvector('german'::regconfig, left(NEW.content_md, chars)), 'B');
            RETURN NEW;
        EXCEPTION WHEN program_limit_exceeded THEN
            IF chars = 0 THEN
                RAISE;
            END IF;
            chars := chars * 3 / 4;
        END;
    END LOOP;
END
$$
"""

DOWN_CHARS = 100_000
GENERATED = (
    "setweight(to_tsvector('german'::regconfig, title), 'A') || "
    "setweight(to_tsvector('simple'::regconfig, title), 'A') || "
    f"setweight(to_tsvector('german'::regconfig, left(content_md, {DOWN_CHARS})), 'B')"
)


def upgrade() -> None:
    op.execute(sa.text("ALTER TABLE page ALTER COLUMN search_tsv DROP EXPRESSION"))
    op.execute(sa.text(SEARCH_TSV))
    op.execute(
        sa.text(
            "CREATE TRIGGER page_search_tsv"
            " BEFORE INSERT OR UPDATE OF title, content_md ON page"
            " FOR EACH ROW EXECUTE FUNCTION herd_page_search_tsv()"
        )
    )


def downgrade() -> None:
    op.execute(sa.text("DROP TRIGGER page_search_tsv ON page"))
    op.execute(sa.text("DROP FUNCTION herd_page_search_tsv()"))
    op.drop_column("page", "search_tsv")
    op.add_column(
        "page",
        sa.Column(
            "search_tsv",
            postgresql.TSVECTOR(),
            sa.Computed(GENERATED, persisted=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_page_search_tsv", "page", ["search_tsv"], unique=False, postgresql_using="gin"
    )

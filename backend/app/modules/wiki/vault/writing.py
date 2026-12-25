"""A space written to as an Obsidian vault (spec 2026-12-25-obsidian)."""

from app.modules.wiki.vault.file_writes import FileWrites
from app.modules.wiki.vault.note_writes import NoteWrites


class VaultWriter(NoteWrites, FileWrites):
    """Every change a vault makes, each in the caller's transaction."""

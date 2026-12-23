"""Semantic search settings (plan M5 rest decisions 16, 17, task 11): `HERD_MODEL_DIR`
and `HERD_INDEX_BATCH`, each with a default and none required. A part of `Settings`
(`config.py` inherits it); `get_settings()` stays the one source.
"""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class SearchSettings(BaseSettings):
    # The directory the embedding model was fetched into (`python -m app.stack
    # fetch-embedding-model`), mounted read only; unset or empty: no model, the search
    # stays full text (API and worker).
    model_dir: Path | None = None
    # Chunks embedded in one call of the model while indexing (worker). The model's memory
    # grows with it: 2,959 MiB at the peak were measured with 8 (review M5 RA11-11).
    index_batch: int = Field(default=8, ge=1, le=256)

    @field_validator("model_dir", mode="before")
    @classmethod
    def _empty_is_none(cls, value: object) -> object:
        return None if value == "" else value

"""Answers of the semantic index's routes (plan M5 rest decision 17, task 11): ids,
states, counts and the model's name; never a chunk's text."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class GenerationOut(BaseModel):
    generation: int
    state: Literal["building", "failed", "ready"] = Field(
        description="failed: worked to its end, but too many sources could not be indexed; "
        "the one in use stays in use"
    )
    model: str = Field(description="the model and revision that builds it")
    matches: bool = Field(description="built by the model this installation fetches")
    jobs_total: int
    jobs_done: int
    jobs_failed: int = Field(
        description="sources that failed three times: given up by a generation being built, "
        "tried again hourly by one in use"
    )
    created_at: datetime
    ready_at: datetime | None


class EmbeddingIndexOut(BaseModel):
    model: str = Field(description="the fixed model and its revision")
    model_present: bool = Field(description="HERD_MODEL_DIR holds that model (this process)")
    model_problem: str | None = Field(
        description="why not: search.model_missing, search.model_unknown, search.model_incomplete"
    )
    semantic: bool = Field(
        description="search uses the index: the model and a ready generation of it are here"
    )
    generations: list[GenerationOut] = Field(
        description="at most two: ready, and building or failed"
    )

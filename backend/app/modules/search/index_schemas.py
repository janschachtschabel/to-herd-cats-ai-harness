"""Answers of the semantic index's routes (plan M5 rest decision 17, task 11): ids,
states, counts and the model's name; never a chunk's text."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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


class ModelInstallOut(BaseModel):
    """Installing the model from the administration (`model_install.py`)."""

    model_config = ConfigDict(from_attributes=True)

    offered: bool = Field(
        description="this installation can: one process does everything and no HERD_MODEL_DIR "
        "names a place the operator fills"
    )
    installed: bool = Field(description="a model fetched this way is here, usable or not")
    running: bool
    cancelling: bool = Field(description="cancelled, and about to end")
    bytes_done: int
    bytes_total: int
    error: str | None = Field(description="why the last one failed (`embedding_model.*`)")
    obstacle: str | None = Field(description="why it cannot begin now (`embedding_model.*`)")
    load_problem: str | None = Field(
        description="the model is here but this process does not hold it: search.memory_low, "
        "search.runtime_missing, search.model_unreadable, search.load_interrupted (the app "
        "ended while it loaded the model and does not try again by itself), …"
    )
    loading: bool = Field(
        description="installed here, and this process has not tried to the end to load it yet"
    )
    disk_needed: int
    disk_free: int | None
    memory_needed: int
    memory_free: int | None


class EmbeddingIndexOut(BaseModel):
    model: str = Field(description="the fixed model and its revision")
    model_present: bool = Field(description="this process finds that model on its disk")
    model_problem: str | None = Field(
        description="why not: search.model_missing, search.model_unknown, search.model_incomplete"
    )
    semantic: bool = Field(
        description="search uses the index: the model and a ready generation of it are here"
    )
    install: ModelInstallOut
    generations: list[GenerationOut] = Field(
        description="at most two: ready, and building or failed"
    )

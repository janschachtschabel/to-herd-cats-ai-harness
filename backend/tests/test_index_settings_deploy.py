"""The semantic index's settings (plan M5 rest, task 11) in both Compose files and the
chart: `HERD_MODEL_DIR` to the API and the worker (empty: off), `HERD_INDEX_BATCH` to the
worker alone, with the code's default and bounds; the model's volume read-only where the
app runs; the image carries the runtime only when built with EMBEDDING_RUNTIME. Not in
the Hostinger stack."""

import json
import re
from pathlib import Path
from typing import Any

import yaml

from app.core.config_search import SearchSettings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy" / "compose"
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"


def _services(file: str) -> dict[str, Any]:
    return dict(yaml.safe_load((COMPOSE / file).read_text(encoding="utf-8"))["services"])


def _environment(file: str, service: str) -> dict[str, str]:
    environment = _services(file)[service].get("environment", {})
    return {str(k): str(v) for k, v in environment.items()}


def _default_of(expression: str) -> str:
    match = re.fullmatch(r"\$\{(HERD_[A-Z_]+):-(.*)\}", expression)
    assert match is not None, expression
    return match.group(2)


def _helper(name: str) -> str:
    text = (CHART / "templates" / "_helpers.tpl").read_text(encoding="utf-8")
    return text.split(f'define "{name}"')[1].split("{{- end -}}\n\n")[0]


def test_the_single_container_takes_both_with_the_codes_defaults() -> None:
    environment = _environment("compose.yml", "app")
    assert _default_of(environment["HERD_MODEL_DIR"]) == ""
    batch = SearchSettings.model_fields["index_batch"].default
    assert _default_of(environment["HERD_INDEX_BATCH"]) == str(batch)
    assert "models:/models:ro" in _services("compose.yml")["app"]["volumes"]


def test_the_nodes_give_the_model_to_api_and_worker_and_the_batch_to_the_worker() -> None:
    for service in ("api-a", "api-b", "worker"):
        assert _default_of(_environment("compose.nodes.yml", service)["HERD_MODEL_DIR"]) == ""
        assert "models:/models:ro" in _services("compose.nodes.yml")[service]["volumes"]
    assert "HERD_INDEX_BATCH" in _environment("compose.nodes.yml", "worker")
    for other in ("api-a", "api-b", "collab-a", "collab-b"):
        assert "HERD_INDEX_BATCH" not in _environment("compose.nodes.yml", other)
    for other in ("collab-a", "collab-b"):
        assert "HERD_MODEL_DIR" not in _environment("compose.nodes.yml", other)


def test_the_fetch_writes_the_volume_only_by_hand() -> None:
    fetch = _services("compose.yml")["fetch-embedding-model"]
    assert fetch["profiles"] == ["embedding"]
    assert fetch["command"] == ["fetch-embedding-model", "--into", "/models"]
    assert fetch["volumes"] == ["models:/models"]


def test_the_chart_with_the_codes_default_and_bounds() -> None:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))["embedding"]
    field = SearchSettings.model_fields["index_batch"]
    assert values == {"existingClaim": "", "fetch": False, "indexBatch": field.default}
    schema = json.loads((CHART / "values.schema.json").read_text(encoding="utf-8"))
    batch = schema["properties"]["embedding"]["properties"]["indexBatch"]
    low = next(m.ge for m in field.metadata if getattr(m, "ge", None) is not None)
    high = next(m.le for m in field.metadata if getattr(m, "le", None) is not None)
    assert (batch["minimum"], batch["maximum"]) == (low, high)
    assert "HERD_INDEX_BATCH" in _helper("herd.workerOwnEnv")
    assert "HERD_INDEX_BATCH" not in _helper("herd.apiOwnEnv")
    for role in ("herd.apiOwnEnv", "herd.workerOwnEnv"):
        assert 'include "herd.embeddingEnv"' in _helper(role)
    assert "embedding" not in _helper("herd.collabOwnEnv")


def test_the_image_carries_the_runtime_only_when_asked() -> None:
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "ARG EMBEDDING_RUNTIME=\n" in text
    assert "${EMBEDDING_RUNTIME:+--extra embedding}" in text
    assert "mkdir /models && chown 10001:10001 /models" in text


def test_not_in_the_hostinger_stack() -> None:
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "HERD_MODEL_DIR" not in text and "HERD_INDEX_BATCH" not in text

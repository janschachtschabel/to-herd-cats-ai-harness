"""The conversion's settings (plan M5 rest, decision 11, task 3) reach the worker in
both Compose files and in the chart, with the code's default and bounds, and no other
role: only the worker's conversion loop reads them. The switch of the lane `docling`
(task 8) is read by whoever queues a file, so it reaches the API and the worker with one
value. Not in the Hostinger stack."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from app.core.config_convert import ConvertSettings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy" / "compose"
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"

CHART_VALUES = {
    "HERD_CONVERT_MAX_BYTES": "convert.maxBytes",
    "HERD_CONVERT_CPU_SECONDS": "convert.cpuSeconds",
}
SWITCH = "HERD_CONVERT_DOCLING"
FIELDS = {f"HERD_{name.upper()}": field for name, field in ConvertSettings.model_fields.items()}
EVERY = sorted(set(FIELDS) - {SWITCH})


def _environment(file: str, service: str) -> dict[str, str]:
    document = yaml.safe_load((COMPOSE / file).read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in document["services"][service].get("environment", {}).items()}


def _default_of(expression: str) -> str:
    match = re.fullmatch(r"\$\{(HERD_[A-Z_]+):-(.*)\}", expression)
    assert match is not None, expression
    return match.group(2)


def _helper(name: str) -> str:
    text = (CHART / "templates" / "_helpers.tpl").read_text(encoding="utf-8")
    body = text.split(f'define "{name}"')[1].split("{{- end -}}")[0]
    if 'include "herd.convertEnv"' in body:
        body += _helper("herd.convertEnv")
    return body


def _value_of(path: str) -> Any:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
    for key in path.split("."):
        values = values[key]
    return values


def test_the_settings_are_the_ones_decision_11_names() -> None:
    assert set(EVERY) == set(CHART_VALUES)
    assert SWITCH in FIELDS


def test_compose_gives_the_switch_off_to_everyone_who_queues_a_file() -> None:
    assert FIELDS[SWITCH].default is False
    assert _default_of(_environment("compose.yml", "app")[SWITCH]) == "false"
    for service in ("api-a", "api-b", "worker"):
        assert _default_of(_environment("compose.nodes.yml", service)[SWITCH]) == "false"
    for service in ("collab-a", "collab-b"):
        assert SWITCH not in _environment("compose.nodes.yml", service)


def test_the_chart_gives_the_switch_off_to_the_api_and_the_worker() -> None:
    assert 'include "herd.convertQueueEnv"' in _helper("herd.apiOwnEnv")
    assert 'include "herd.convertQueueEnv"' in _helper("herd.workerOwnEnv")
    assert "convertQueueEnv" not in _helper("herd.collabOwnEnv")
    assert f"- name: {SWITCH}\n" in _helper("herd.convertQueueEnv")
    assert _value_of("convert.docling.enabled") is False
    schema = json.loads((CHART / "values.schema.json").read_text(encoding="utf-8"))
    docling = schema["properties"]["convert"]["properties"]["docling"]
    assert docling["properties"]["enabled"]["type"] == "boolean"


@pytest.mark.parametrize("name", EVERY)
def test_the_single_container_takes_each_with_its_default(name: str) -> None:
    environment = _environment("compose.yml", "app")
    assert _default_of(environment[name]) == str(FIELDS[name].default)


@pytest.mark.parametrize("name", EVERY)
def test_the_nodes_give_each_to_the_worker_alone(name: str) -> None:
    assert _default_of(_environment("compose.nodes.yml", "worker")[name]) == str(
        FIELDS[name].default
    )
    for other in ("api-a", "api-b", "collab-a", "collab-b"):
        assert name not in _environment("compose.nodes.yml", other)


@pytest.mark.parametrize("name", EVERY)
def test_the_chart_gives_each_to_the_worker_alone_with_the_codes_bounds(name: str) -> None:
    assert f"- name: {name}\n" in _helper("herd.workerOwnEnv")
    assert f"- name: {name}\n" not in _helper("herd.apiOwnEnv")
    assert f"- name: {name}\n" not in _helper("herd.collabOwnEnv")
    assert _value_of(CHART_VALUES[name]) == FIELDS[name].default
    schema = json.loads((CHART / "values.schema.json").read_text(encoding="utf-8"))
    key = CHART_VALUES[name].split(".")[1]
    property_ = schema["properties"]["convert"]["properties"][key]
    bounds = {type(m).__name__: m for m in FIELDS[name].metadata}
    assert property_["minimum"] == bounds["Ge"].ge
    assert property_["maximum"] == bounds["Le"].le


def test_the_hostinger_stack_takes_none_of_them() -> None:
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "HERD_CONVERT_" not in text


@pytest.mark.parametrize(
    ("path", "service"),
    [
        (COMPOSE / "compose.yml", "app"),
        (COMPOSE / "compose.nodes.yml", "worker"),
        (ROOT / "docker-compose.yml", "app"),
    ],
)
def test_every_converting_service_spools_into_a_writable_data(path: Path, service: str) -> None:
    """Review M5 RA3-2: the conversion loop spools each file to HERD_DATA_DIR/tmp on a
    read-only root; every service that runs the worker (role all or worker) mounts a
    writable /data, also with compose.s3.yml (which leaves the volumes alone)."""
    services = yaml.safe_load(path.read_text(encoding="utf-8"))["services"]
    mounts = [str(m) for m in services[service].get("volumes", [])]
    assert any(m.split(":")[1:] == ["/data"] for m in mounts), mounts
    s3 = yaml.safe_load((COMPOSE / "compose.s3.yml").read_text(encoding="utf-8"))["services"]
    assert all("volumes" not in s3.get(name, {}) for name in ("app", "worker"))

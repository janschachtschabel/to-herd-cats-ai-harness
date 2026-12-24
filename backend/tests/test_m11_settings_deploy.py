"""Every mail and Drive setting (plan M11 decision 26, ruling MB-6) reaches the roles that
read it in both Compose files and in the chart, with the code's default, and never a role
that does not: the API and the worker read the limits of reading and sending a mail,
the private mail hosts and the most of a Drive file alike; the intake's interval and an
agent run's caps are the worker's alone. Not in the Docker server stack (decision 26)."""

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from app.core.config_drive import DriveSettings
from app.core.config_mail import MailSettings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy" / "compose"
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"

WORKER_ONLY = {
    "HERD_MAIL_POLL_MINUTES",
    "HERD_MAIL_MAX_READS_PER_RUN",
    "HERD_MAIL_MAX_SENDS_PER_RUN",
    "HERD_DRIVE_MAX_READS_PER_RUN",
}
# The chart's value of each setting.
CHART_VALUES = {
    "HERD_MAIL_ALLOWED_HOSTS": "mail.allowedHosts",
    "HERD_MAIL_MAX_BYTES": "mail.maxBytes",
    "HERD_MAIL_TEXT_FETCH_BYTES": "mail.textFetchBytes",
    "HERD_MAIL_PARSE_CPU_SECONDS": "mail.parseCpuSeconds",
    "HERD_MAIL_SEND_PER_DAY": "mail.sendPerDay",
    "HERD_MAIL_POLL_MINUTES": "mail.pollMinutes",
    "HERD_MAIL_MAX_READS_PER_RUN": "mail.maxReadsPerRun",
    "HERD_MAIL_MAX_SENDS_PER_RUN": "mail.maxSendsPerRun",
    "HERD_DRIVE_READ_MAX_BYTES": "drive.readMaxBytes",
    "HERD_DRIVE_MAX_READS_PER_RUN": "drive.maxReadsPerRun",
}


def _defaults() -> dict[str, str]:
    found: dict[str, str] = {}
    for model in (MailSettings, DriveSettings):
        for name, field in model.model_fields.items():
            found[f"HERD_{name.upper()}"] = str(field.default)
    return found


DEFAULTS = _defaults()
EVERY = sorted(DEFAULTS)


def _environment(file: str, service: str) -> dict[str, str]:
    document = yaml.safe_load((COMPOSE / file).read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in document["services"][service]["environment"].items()}


def _default_of(expression: str) -> str:
    match = re.fullmatch(r"\$\{(HERD_[A-Z_]+):-(.*)\}", expression)
    assert match is not None, expression
    return match.group(2)


def _helper(name: str) -> str:
    text = (CHART / "templates" / "_helpers.tpl").read_text(encoding="utf-8")
    body = text.split(f'define "{name}"')[1].split("{{- end -}}")[0]
    for included in re.findall(r'include "(herd\.[A-Za-z]+Env)"', body):
        if included in ("herd.driveEnv", "herd.mailEnv"):
            body += _helper(included)
    return body


def _value_of(path: str) -> Any:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
    for key in path.split("."):
        values = values[key]
    return values


def test_the_settings_are_the_ones_decision_26_names() -> None:
    assert set(EVERY) == set(CHART_VALUES)


@pytest.mark.parametrize("name", EVERY)
def test_the_single_container_takes_every_setting_with_its_default(name: str) -> None:
    environment = _environment("compose.yml", "app")
    assert _default_of(environment[name]) == DEFAULTS[name]


@pytest.mark.parametrize("name", EVERY)
def test_the_nodes_give_each_setting_to_the_roles_that_read_it(name: str) -> None:
    worker = _environment("compose.nodes.yml", "worker")
    api = _environment("compose.nodes.yml", "api-a")
    collab = _environment("compose.nodes.yml", "collab-a")
    assert _default_of(worker[name]) == DEFAULTS[name]
    assert name not in collab
    if name in WORKER_ONLY:
        assert name not in api
    else:
        assert _default_of(api[name]) == DEFAULTS[name]
        assert api[name] == worker[name]  # the same value for both roles


@pytest.mark.parametrize("name", EVERY)
def test_the_chart_gives_each_setting_to_the_roles_that_read_it(name: str) -> None:
    api, worker = _helper("herd.apiOwnEnv"), _helper("herd.workerOwnEnv")
    assert f"- name: {name}\n" in worker
    assert (f"- name: {name}\n" in api) is (name not in WORKER_ONLY)
    assert f"- name: {name}\n" not in _helper("herd.collabOwnEnv")
    value = _value_of(CHART_VALUES[name])
    shown = ",".join(value) if isinstance(value, list) else str(value)
    assert shown == DEFAULTS[name]


def test_the_docker_server_stack_takes_none_of_them() -> None:
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert not re.search(r"HERD_(MAIL|DRIVE)_", text)


def test_the_mail_ports_are_open_by_default_for_the_api_and_the_worker() -> None:
    ports = {port["port"] for rule in _value_of("mail.egress") for port in rule["ports"]}
    assert ports == {993, 143, 465, 587}
    policy = (CHART / "templates" / "networkpolicy.yaml").read_text(encoding="utf-8")
    block = policy.split("{{- with .Values.mail.egress }}")[1].split("{{- end }}")[0]
    assert "values: [api, worker]" in block and "policyTypes: [Egress]" in block

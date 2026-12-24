"""HERD_DEMO_ENABLED (plan Schlusspaket decision 9) reaches the API in both Compose
files and the chart's API pods, with the code's default, and never the worker; the
Docker server stack does not name it (its default holds there, invariant S7)."""

from pathlib import Path

import yaml

from app.core.config_demo import DemoSettings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy" / "compose"
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"
NAME = "HERD_DEMO_ENABLED"
DEFAULT = str(DemoSettings.model_fields["demo_enabled"].default).lower()


def _environment(file: str, service: str) -> dict[str, str]:
    document = yaml.safe_load((COMPOSE / file).read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in document["services"][service]["environment"].items()}


def test_compose_gives_it_to_the_api_alone() -> None:
    expected = f"${{{NAME}:-{DEFAULT}}}"
    assert _environment("compose.yml", "app")[NAME] == expected
    for api in ("api-a", "api-b"):
        assert _environment("compose.nodes.yml", api)[NAME] == expected
    assert NAME not in _environment("compose.nodes.yml", "worker")


def test_the_chart_holds_the_code_default() -> None:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
    assert str(values["demo"]["enabled"]).lower() == DEFAULT == "true"
    helpers = (CHART / "templates" / "_helpers.tpl").read_text(encoding="utf-8")
    api = helpers.split('define "herd.apiOwnEnv"')[1].split("{{- end -}}")[0]
    worker = helpers.split('define "herd.workerOwnEnv"')[1].split("{{- end -}}")[0]
    assert 'include "herd.demoApiEnv"' in api
    assert "demoApiEnv" not in worker and NAME not in worker


def test_the_docker_server_stack_leaves_it_to_its_default() -> None:
    for name in ("docker-compose.yml", ".env.example"):
        assert NAME not in (ROOT / name).read_text(encoding="utf-8"), name

"""HERD_SETUP_ENABLED (plan Einrichtungsassistent, decision 13) reaches the API in both
Compose files and the chart's API pods, with the code's default, and never the worker
or collab; the Docker server stack does not name it (its default holds there: the wizard is
its simplest way in, invariant E4)."""

from pathlib import Path

import yaml

from app.core.config_setup import SetupSettings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy" / "compose"
CHART = ROOT / "deploy" / "helm" / "to-herd-cats-ai"
NAME = "HERD_SETUP_ENABLED"
DEFAULT = str(SetupSettings.model_fields["setup_enabled"].default).lower()


def _environment(file: str, service: str) -> dict[str, str]:
    document = yaml.safe_load((COMPOSE / file).read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in document["services"][service]["environment"].items()}


def test_compose_gives_it_to_the_api_alone() -> None:
    expected = f"${{{NAME}:-{DEFAULT}}}"
    assert _environment("compose.yml", "app")[NAME] == expected
    for api in ("api-a", "api-b"):
        assert _environment("compose.nodes.yml", api)[NAME] == expected
    for other in ("worker", "migrate", "collab-a", "collab-b"):
        assert NAME not in _environment("compose.nodes.yml", other), other


def test_the_chart_holds_the_code_default_for_the_api_alone() -> None:
    values = yaml.safe_load((CHART / "values.yaml").read_text(encoding="utf-8"))
    assert str(values["setup"]["enabled"]).lower() == DEFAULT == "true"
    helpers = (CHART / "templates" / "_helpers.tpl").read_text(encoding="utf-8")
    api = helpers.split('define "herd.apiOwnEnv"')[1].split("{{- end -}}")[0]
    worker = helpers.split('define "herd.workerOwnEnv"')[1].split("{{- end -}}")[0]
    assert 'include "herd.setupApiEnv"' in api
    assert "setupApiEnv" not in worker and NAME not in worker
    others = [p for p in (CHART / "templates").iterdir() if p.name != "_helpers.tpl"]
    for template in others:
        assert NAME not in template.read_text(encoding="utf-8"), template.name


def test_the_docker_server_stack_leaves_it_to_its_default() -> None:
    for name in ("docker-compose.yml", ".env.example"):
        assert "HERD_SETUP" not in (ROOT / name).read_text(encoding="utf-8"), name

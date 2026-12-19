"""Whole-app review, angle 5 (documents and delivery): proof G5-2.

G5-2: the Compose reference (`deploy/compose/compose.yml`, the path of
`docs/INSTALLATION.md`, in German `docs/de/INSTALLATION.md`) runs an image that exists only on the operator's own server:
`to-herd-cats-ai:${HERD_IMAGE_TAG:-local}`, no registry, made by the service's `build:`
section (`docker compose up -d --build`). `docs/OPERATIONS.md`, "Updating an
installation" (in German `docs/de/BETRIEB.md`, "Update einer Installation"), which INSTALLATION.md sends that operator to, tells her to update with
`docker compose pull && docker compose up -d --wait`. No registry holds that image, so
the pull brings nothing (Compose only warns for a service it could build), and `up`
without `--build` keeps the image that is there: the old version goes on running after
an "update". The instruction must build.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy/compose/compose.yml"
# Each language's operations document and the heading of its update section.
UPDATE_SECTIONS = pytest.mark.parametrize(
    ("document", "heading"),
    [
        (ROOT / "docs/OPERATIONS.md", "**Updating an installation:**"),
        (ROOT / "docs/de/BETRIEB.md", "**Update einer Installation:**"),
    ],
    ids=["en", "de"],
)


def _app_service() -> dict[str, object]:
    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    app = services["app"]
    assert isinstance(app, dict)
    return app


def _compose_update_step(document: Path, heading: str) -> str:
    """The numbered step of the update section that names Compose's command."""
    text = document.read_text(encoding="utf-8")
    section = text.split(heading, 1)[1]
    steps = re.split(r"(?m)^\d+\. ", section)
    found = [step for step in steps if "Compose:" in step and "docker compose up" in step]
    assert len(found) == 1, "expected one step that updates a Compose installation"
    return " ".join(found[0].split())


def test_the_compose_reference_runs_a_locally_built_image() -> None:
    """The premise: nothing to pull, the image comes from the checkout."""
    app = _app_service()
    image = str(app["image"])
    assert "/" not in image.split(":", 1)[0], "the image has a registry now: review G5-2"
    assert "build" in app


@UPDATE_SECTIONS
def test_the_documented_compose_update_builds_the_new_image(document: Path, heading: str) -> None:
    step = _compose_update_step(document, heading)
    builds = "--build" in step or "docker compose build" in step
    assert builds, (
        f"{document.name} updates a Compose installation without building, but "
        "deploy/compose/compose.yml's image is built locally and no registry holds it: " + step
    )

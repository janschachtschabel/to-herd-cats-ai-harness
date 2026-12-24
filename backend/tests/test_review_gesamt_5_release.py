"""Whole-app review, angle 5 (documents and delivery): proofs G5-1.

G5-1: the Docker server stack (root `docker-compose.yml`) runs the image tag
`${HERD_IMAGE_TAG:-1.0}`. `release.yml` publishes a tag `vX.Y.Z` as `:X.Y.Z` and
`:X.Y`, and `v1.0.0` was never published (final package decision 18: the one tag is
`v1.1.0`). Nothing ties the stack's default to the version: the release gate
(`check-chart-version.sh`, the first step of `release.yml`) lets `v1.1.0` through while
the stack still defaults to `1.0`, a tag no release ever pushes, so the documented
first deploy with an empty `.env` cannot pull its image. Since 18 Dec 2026 the default
is `latest`, which every release publishes; the gate holds the stack and release.yml to
it.
"""

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATE = Path("deploy/helm/scripts/check-chart-version.sh")
FILES = (
    GATE,
    Path("deploy/helm/to-herd-cats-ai/Chart.yaml"),
    Path("backend/pyproject.toml"),
    Path("docker-compose.yml"),
    Path(".env.example"),
    Path(".github/workflows/release.yml"),
)


def _tree(tmp_path: Path) -> Path:
    for file in FILES:
        target = tmp_path / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / file, target)
    return tmp_path


def _gate(tree: Path, tag: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(tree / GATE), tag], capture_output=True, text=True, check=False
    )


def test_the_gate_passes_the_tree_as_it_is(tmp_path: Path) -> None:
    """The control: today's versions and today's default agree (X.Y.Z and X.Y)."""
    tree = _tree(tmp_path)
    version = re.search(r'(?m)^version = "([^"]+)"', (tree / "backend/pyproject.toml").read_text())
    assert version is not None
    assert _gate(tree, f"v{version.group(1)}").returncode == 0


def test_a_stack_whose_default_tag_no_release_publishes_is_refused(tmp_path: Path) -> None:
    """Since 18 Dec 2026 the stack defaults to `latest` (every redeploy takes the newest
    release); a pinned default such as the old `1.0` that no release publishes again
    is refused, in docker-compose.yml and in .env.example."""
    tree = _tree(tmp_path)
    compose = tree / "docker-compose.yml"
    defaults = set(
        re.findall(r"to-herd-cats-ai:\$\{HERD_IMAGE_TAG:-([^}]+)\}", compose.read_text())
    )
    assert defaults == {"latest"}  # the tree as it is agrees
    compose.write_text(compose.read_text().replace("HERD_IMAGE_TAG:-latest", "HERD_IMAGE_TAG:-1.0"))
    env = tree / ".env.example"
    env.write_text(env.read_text().replace("Empty: latest,", "Empty: 1.0,"))

    result = _gate(tree, "v" + _version(tree))

    assert result.returncode != 0, result.stdout
    assert "docker-compose.yml image default" in result.stderr
    assert ".env.example" in result.stderr


def test_a_release_that_does_not_publish_latest_is_refused(tmp_path: Path) -> None:
    tree = _tree(tmp_path)
    release = tree / ".github/workflows/release.yml"
    release.write_text(release.read_text().replace('docker push "$IMAGE:latest"', ""))

    result = _gate(tree, "v" + _version(tree))

    assert result.returncode != 0, result.stdout
    assert "release.yml does not publish :latest" in result.stderr


def _version(tree: Path) -> str:
    found = re.search(r'(?m)^version = "([^"]+)"', (tree / "backend/pyproject.toml").read_text())
    assert found is not None
    return found.group(1)

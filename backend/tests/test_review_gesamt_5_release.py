"""Whole-app review, angle 5 (documents and delivery): proofs G5-1.

G5-1: the Hostinger stack (root `docker-compose.yml`) runs the image tag
`${HERD_IMAGE_TAG:-1.0}`. `release.yml` publishes a tag `vX.Y.Z` as `:X.Y.Z` and
`:X.Y`, and `v1.0.0` was never published (final package decision 18: the one tag is
`v1.1.0`). Nothing ties the stack's default to the version: the release gate
(`check-chart-version.sh`, the first step of `release.yml`) lets `v1.1.0` through while
the stack still defaults to `1.0`, a tag no release ever pushes, so the documented
first deploy with an empty `.env` cannot pull its image.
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
)


def _tree(tmp_path: Path) -> Path:
    for file in FILES:
        target = tmp_path / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / file, target)
    return tmp_path


def _bump(tree: Path, version: str) -> None:
    """What Task 14 does: pyproject and the chart, nothing else."""
    pyproject = tree / "backend/pyproject.toml"
    pyproject.write_text(
        re.sub(r'(?m)^version = "[^"]+"', f'version = "{version}"', pyproject.read_text(), count=1)
    )
    chart = tree / "deploy/helm/to-herd-cats-ai/Chart.yaml"
    text = re.sub(r"(?m)^version: .*$", f"version: {version}", chart.read_text())
    chart.write_text(re.sub(r"(?m)^appVersion: .*$", f'appVersion: "{version}"', text))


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


def test_a_release_whose_hostinger_default_tag_it_never_publishes_is_refused(
    tmp_path: Path,
) -> None:
    tree = _tree(tmp_path)
    found = re.search(
        r'(?m)^version = "(\d+)\.(\d+)\.\d+"', (tree / "backend/pyproject.toml").read_text()
    )
    assert found is not None
    major, minor = int(found.group(1)), int(found.group(2))
    compose = (tree / "docker-compose.yml").read_text()
    defaults = set(re.findall(r"to-herd-cats-ai:\$\{HERD_IMAGE_TAG:-([^}]+)\}", compose))
    assert defaults == {f"{major}.{minor}"}  # the tree as it is agrees
    bumped = f"{major}.{minor + 1}.0"
    _bump(tree, bumped)  # the release publishes :X.Y+1.0 and :X.Y+1, never :X.Y

    result = _gate(tree, f"v{bumped}")

    assert result.returncode != 0, (
        f"release gate passed v{bumped} although docker-compose.yml still defaults to "
        f"the image tag {major}.{minor}, which this release does not publish: " + result.stdout
    )
    assert "docker-compose.yml image default" in result.stderr
    assert ".env.example" in result.stderr

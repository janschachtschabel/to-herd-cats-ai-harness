"""The smoke scripts that drive Docker (CI's image and restore jobs) run under
`set -o pipefail`. A pipeline that ends in `grep -q` fails there even when the line is
found: grep stops reading at the first match, the command in front of it (`docker
compose exec`, `logs`, `ps`, curl) loses its next write to the closed pipe and exits
non-zero, and pipefail makes that the pipeline's status. The worker's /metrics (over 8
KiB, written in two pieces) failed the SMOKE_NODES run this way (CI run 43837783262:
"worker does not report exactly one fired term" with the counter at 1). So these
scripts read the output whole first and grep the value (`grep -q ... <<<"$value"`)."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = [
    ROOT / "deploy" / "compose" / "smoke.sh",
    ROOT / "deploy" / "scripts" / "docker-server-smoke.sh",
    ROOT / "deploy" / "scripts" / "restore-rehearsal.sh",
]
# A single `|` (not `||`) followed by grep whose options include q (-q, -Eq, -qx, -E -q).
PIPED_QUIET_GREP = re.compile(r"(?<!\|)\|(?!\|)\s*grep(?:\s+-[A-Za-z]+)*?\s+-[A-Za-z]*q")


def _commands(script: Path) -> list[str]:
    """The script's commands with continuation lines joined, comments left out."""
    text = script.read_text(encoding="utf-8").replace("\\\n", " ")
    return [line for line in text.splitlines() if not line.lstrip().startswith("#")]


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.name)
def test_no_pipeline_ends_in_a_quiet_grep_under_pipefail(script: Path) -> None:
    assert "set -euo pipefail" in script.read_text(encoding="utf-8")
    piped = [line.strip() for line in _commands(script) if PIPED_QUIET_GREP.search(line)]
    assert piped == [], f"{script.name}: read the output first, then grep -q <<<: {piped}"


def test_the_rule_sees_the_forms_it_forbids() -> None:
    assert PIPED_QUIET_GREP.search("docker compose exec -T worker python -c x | grep -Eq '^a 1$'")
    assert PIPED_QUIET_GREP.search("curl -s url | grep -q 'id=\"root\"'")
    assert PIPED_QUIET_GREP.search("cmd | tail -1 | grep -qx ok")
    assert PIPED_QUIET_GREP.search("cmd | grep -E -q x")
    assert not PIPED_QUIET_GREP.search("grep -Eq '^a 1$' <<<\"$metrics\" || fail x")
    assert not PIPED_QUIET_GREP.search("backed_up || fail x")
    assert not PIPED_QUIET_GREP.search("cmd | grep -E x >/dev/null")


def test_the_websocket_waits_for_announced_collab_instances() -> None:
    """`up --wait` means healthy, not announced: a collab instance announces itself every
    5 s from its start, so one that started before the API nodes listened is unknown to
    the relay for up to 5 s more, and the relay answers 4502 (CI run 44391448359, the
    SMOKE_NODES run: both announcements failed, the WebSocket came 0.3 s before the
    next). The smoke opens the WebSocket only once the instances are live."""
    commands = "\n".join(_commands(ROOT / "deploy" / "compose" / "smoke.sh"))
    wait = re.search(r"for _ in \$\(seq \d+\); do \[\[ \$\(live_instances\) == ", commands)
    websocket = commands.find("ws://127.0.0.1:8080/collab/")
    assert wait is not None, "no bounded wait for the live collab instances"
    assert 0 <= wait.start() < websocket


def test_the_search_is_asked_in_every_mode() -> None:
    """Plan M5 rest Task 13: without a model a word finds the uploaded file in every run
    of CI; with the real one (`SMOKE_EMBEDDING`, workflow Models) a question in other
    words finds the converted PDF, once the model was fetched as an operator fetches it."""
    script = (ROOT / "deploy" / "compose" / "smoke.sh").read_text(encoding="utf-8")
    commands = "\n".join(_commands(ROOT / "deploy" / "compose" / "smoke.sh"))
    fetch = commands.find("--profile embedding run --rm fetch-embedding-model")
    assert 0 <= fetch < commands.find(" up -d ")
    by_word = commands.find('found_files "$base_b" smoke')
    assert commands.find('echo "SMOKE OK (convert)"') < by_word < commands.find("live_instances()")
    assert "import onnxruntime, tokenizers" in commands
    question = re.search(r'^\s*question="(.+)"$', script, re.M)
    assert question is not None
    samples = (ROOT / "backend" / "scripts" / "convert_samples.py").read_text(encoding="utf-8")
    telling = [w for w in re.findall(r"\w+", question[1]) if len(w) > 5]
    assert telling and not [w for w in telling if w.lower() in samples.lower()]

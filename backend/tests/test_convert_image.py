"""The convert image (Dockerfile.convert, plan M5 rest task 8), read without Docker: what
it needs reaches the build, its licences are judged and shipped, and nothing it must not
carry comes in. The workflow Models builds it and converts real files in it."""

import re
from fnmatch import fnmatch
from typing import Any

import yaml

from app.core.migrations import MIGRATIONS_DIR
from app.modules.conversion.docling_child import LANGUAGES
from scripts.check_licenses import CPU_PINS
from tests.test_convert_environment import PIN
from tests.test_image_contents import ROOT, in_context

TEXT = (ROOT / "Dockerfile.convert").read_text(encoding="utf-8")
MAIN = (ROOT / "Dockerfile").read_text(encoding="utf-8")
STAGES = {
    match[1]: body
    for body in TEXT.split("\nFROM ")[1:]
    if (match := re.search(r"\bAS (\w+)$", body.split("\n", 1)[0]))
}
RUNTIME = TEXT.rsplit("\nFROM ", 1)[1]


def test_every_file_it_copies_reaches_the_build() -> None:
    copied = [
        source
        for line in re.findall(r"^COPY (?!--from)(.+)$", TEXT, re.M)
        for source in line.split()[:-1]
    ]
    assert "backend/convert/torch-cpu.txt" in copied
    for path in copied:
        assert (ROOT / path).exists(), path
        assert in_context(path), path


def test_it_carries_the_migrations_ready_compares_the_database_with() -> None:
    """Without them `/ready` can never answer 200 (`core/migrations.MIGRATIONS_DIR`)."""
    assert MIGRATIONS_DIR == ROOT / "backend" / "alembic"
    assert "COPY backend/app ./app\nCOPY backend/alembic ./alembic\n" in STAGES["python"]


def test_torch_comes_by_hash_from_the_cpu_index() -> None:
    install = re.search(r"uv pip install(.*?)torch-cpu\.txt", STAGES["docling"], re.S)
    assert install is not None
    assert "--require-hashes" in install[1] and "--no-deps" in install[1]
    assert "--index-url https://download.pytorch.org/whl/cpu" in install[1]
    assert PIN.search("torch==2.15.0+cpu")


def test_the_licences_are_judged_and_their_texts_shipped() -> None:
    docling = STAGES["docling"]
    assert "/app/convert/bin/python scripts/check_licenses.py convert" in docling
    assert "scripts/convert_licenses.py licenses /licenses" in docling
    assert "COPY --from=docling /licenses /app/licenses/convert" in RUNTIME
    assert "COPY LICENSE NOTICE /app/" in RUNTIME


def test_lxml_is_built_without_lgpl_libraries() -> None:
    """Review M5 task 8, RA8-3: PyPI's wheel links GNU libiconv, Debian's libxslt loads
    libgcrypt."""
    assert "--without-crypto" in STAGES["libxslt"] and "--disable-shared" in STAGES["libxslt"]
    # Re-check RC8-1: Debian's patched source of the base image's release
    assert "apt-get source --only-source libxslt" in STAGES["libxslt"]
    assert "SOURCE" in STAGES["docling"]  # its version stands beside the licence texts
    assert "libxslt1-dev" not in TEXT and "libxslt1.1" not in TEXT
    sync = re.search(r"XSLT_CONFIG=/opt/libxslt/\S+(.*?)\n[^ ]", STAGES["docling"], re.S)
    assert sync is not None
    assert "uv sync --locked --no-dev --no-binary-package lxml" in sync[1]
    # Debian's xslt-config names no directories: without these the link fails
    assert "CPATH=/opt/libxslt/include" in sync[1] and "LIBRARY_PATH=/opt/libxslt/lib" in sync[1]
    assert re.search(r"apt-get install .*\blibxml2\b", RUNTIME)
    assert "lxml.etree" in RUNTIME  # the final check loads it with the runtime's libraries


def test_a_static_libxslt_finds_what_debians_libxml2_was_linked_with() -> None:
    """Built without shared libraries, libxslt links libxml2's private ones by name
    (`-lz -llzma`), and lxml after it, which asks `xslt-config`: Debian's libxml2-dev
    brings neither's headers nor links (workflow Models, run 51495468484)."""
    for stage in ("libxslt", "docling"):
        installed = re.search(r"apt-get install -y (.*?)\n[A-Z]", STAGES[stage], re.S)
        assert installed is not None, stage
        assert {"libxml2-dev", "zlib1g-dev", "liblzma-dev"} <= set(installed[1].split()), stage


def test_the_pins_lie_where_the_gate_looks() -> None:
    docling = STAGES["docling"]
    assert re.search(r"WORKDIR /src/convert\nCOPY .*torch-cpu\.txt \./", docling)
    assert re.search(r"WORKDIR /src\nCOPY backend/scripts/check_licenses\.py", docling)
    assert CPU_PINS == ROOT / "backend/convert/torch-cpu.txt"


def test_the_fonts_nobody_may_pass_on_are_taken_out() -> None:
    assert re.search(r'rm -r "\$fonts/Microsoft" "\$fonts/_unloaded"', STAGES["docling"])


def test_tesseract_is_built_without_what_it_does_not_need() -> None:
    build = STAGES["tesseract"]
    for off in ("TIFF", "ARCHIVE", "CURL"):
        assert f"-DDISABLE_{off}=ON" in build
    for off in ("JPEG", "TIFF", "GIF", "WEBP", "OPENJPEG"):
        assert f"-DENABLE_{off}=OFF" in build
    assert "tesseract-ocr" not in RUNTIME and "libleptonica" not in RUNTIME  # Debian's
    for language in LANGUAGES:
        assert f"/{language}.traineddata" in STAGES["tessdata"]
    assert "TESSDATA_PREFIX=/usr/local/share/tessdata" in RUNTIME


def test_everything_fetched_is_checked() -> None:
    added = re.findall(r"^ADD (.*)$", TEXT, re.M)
    assert added
    assert all(line.startswith("--checksum=sha256:") for line in added)


def test_the_role_and_its_paths_are_set() -> None:
    for line in (
        "HERD_ROLE=convert",
        "HERD_MODEL_DIR=/models",
        "HERD_CONVERT_DOCLING_PYTHON=/app/convert/bin/python",
    ):
        assert line in RUNTIME
    assert "USER 10001:10001" in RUNTIME
    assert "postgresql-client" not in TEXT and "node" not in TEXT.lower()


def test_both_images_share_base_and_version_and_the_app_image_holds_no_docling() -> None:
    for name in ("PYTHON_IMAGE", "UV_VERSION", "VERSION"):
        found = [re.search(rf"^ARG {name}=(\S+)$", text, re.M) for text in (TEXT, MAIN)]
        assert found[0] and found[1] and found[0][1] == found[1][1], name
    assert "docling" not in MAIN.lower()
    assert "tesseract" not in MAIN.lower()


PROVEN = "./.github/actions/convert-image"


def _jobs(workflow: str) -> dict[str, Any]:
    path = ROOT / ".github" / "workflows" / workflow
    return dict(yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"])


def _runs(job: dict[str, Any]) -> str:
    return "\n".join(step.get("run", "") for step in job["steps"])


def test_ci_converts_real_files_with_the_image_it_built() -> None:
    [_, proven] = _jobs("models.yml")["convert"]["steps"]
    assert proven == {"uses": PROVEN, "with": {"embedding": "1"}}
    job = yaml.safe_load((ROOT / PROVEN / "action.yml").read_text(encoding="utf-8"))["runs"]
    assert all(step.get("shell") == "bash" for step in job["steps"] if "run" in step)
    runs = _runs(job)
    for step in (
        "docker build -f Dockerfile.convert",
        "fetch-docling-models.sh",
        "convert_samples.py",
        "scripts.convert_check",
        "deploy/compose/smoke.sh",
    ):
        assert step in runs, step
    check = next(s["run"] for s in job["steps"] if "convert_check" in s.get("run", ""))
    assert "--network none" in check
    (smoke,) = [s["env"] for s in job["steps"] if "SMOKE_CONVERT" in s.get("env", {})]
    assert smoke["SMOKE_CONVERT"] == "1"
    # The embedding model too (Task 13), where the workflow asks for it; a release does not.
    assert smoke["SMOKE_EMBEDDING"] == "${{ inputs.embedding }}"
    assert any("trivy-action" in s.get("uses", "") for s in job["steps"])


def test_a_release_publishes_the_very_image_that_converted_files() -> None:
    """Review M5 RA8-15: it built a second one, which nothing had tried. Re-check RC8-8: the
    job that builds and runs it may not publish; the one that publishes runs nothing."""
    jobs = _jobs("release.yml")
    prove, publish = jobs["prove-convert"], jobs["publish-convert"]
    assert set(prove["needs"]) == {"version", "ci"}
    assert prove["permissions"] == {"contents": "read"}
    assert publish["permissions"] == {"packages": "write"}
    assert set(publish["needs"]) == {"version", "prove-convert"}
    (proven,) = [step for step in prove["steps"] if step.get("uses") == PROVEN]
    assert "embedding" not in proven["with"]
    used = [step.get("uses", "").split("@")[0] for step in prove["steps"]]
    assert used.index(PROVEN) < used.index("actions/upload-artifact")
    assert "docker/login-action" not in used
    assert "docker save" in _runs(prove) and "docker push" not in _runs(prove)

    used = [step.get("uses", "").split("@")[0] for step in publish["steps"]]
    assert used == ["actions/download-artifact", "", "docker/login-action", ""]
    runs = _runs(publish)
    assert '[ "$loaded" = "$PROVEN" ]' in publish["steps"][1]["run"]
    assert "docker build" not in runs and "docker run" not in runs
    for tag in ("$VERSION", "$MINOR"):
        assert f'docker tag to-herd-cats-ai-convert:local "$image:{tag}"' in runs
        assert f'docker push "$image:{tag}"' in runs
    # huggingface.co away must not hold up the app itself
    assert set(jobs["publish"]["needs"]) == {"version", "ci"}


def test_the_job_runs_when_anything_the_role_is_made_of_changes() -> None:
    """RA8-16: the role's start, its rows and its dependencies too."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/models.yml").read_text())
    paths = workflow[True]["pull_request"]["paths"]  # YAML reads `on` as a boolean
    for changed in (
        "backend/app/launch.py",
        "backend/app/modules/wiki/conversion_outcome.py",
        "backend/app/modules/conversion/docling_child.py",
        "backend/app/worker/conversion.py",
        "backend/pyproject.toml",
        ".github/actions/convert-image/action.yml",
        "Dockerfile.convert",
    ):
        assert any(fnmatch(changed, path) for path in paths), changed

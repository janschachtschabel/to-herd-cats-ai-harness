"""The convert image (Dockerfile.convert, plan M5 rest task 8), read without Docker: what
it needs reaches the build, its licences are judged and shipped, and nothing it must not
carry comes in. The workflow Models builds it and converts real files in it."""

import re

from app.modules.conversion.docling_child import LANGUAGES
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

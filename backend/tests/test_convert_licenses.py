"""The licence texts the convert image carries (scripts/convert_licenses.py): taken from
the installed packages, never typed; a package without any text stops the build."""

from importlib import metadata
from pathlib import Path

import pytest

from app.modules.conversion import docling_models
from scripts import convert_licenses

SUPPLIED = Path(__file__).resolve().parents[1] / "licenses" / "convert"
REPOSITORY = SUPPLIED.parents[2]


def _package(
    site: Path, name: str, version: str, texts: dict[str, str], license_line: str = "License: MIT"
) -> None:
    info = site / f"{name}-{version}.dist-info"
    info.mkdir(parents=True)
    (info / "METADATA").write_text(
        f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\n{license_line}\n"
    )
    record = [f"{info.name}/METADATA,,"]
    for path, text in texts.items():
        target = site / path.replace("INFO", info.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        record.append(f"{target.relative_to(site)},,")
    (info / "RECORD").write_text("\n".join(record) + "\n")


def _installed(site: Path) -> list[metadata.Distribution]:
    return list(metadata.distributions(path=[str(site)]))


def test_every_text_a_wheel_carries_is_copied_with_its_place(tmp_path: Path) -> None:
    _package(
        tmp_path / "site",
        "pypdfium2",
        "5.15.2",
        {
            "INFO/licenses/LICENSES/Apache-2.0.txt": "apache",
            "INFO/licenses/BUILD_LICENSES/freetype.txt": "ftl",
            "parse/cmap/LICENSE.md": "adobe",
            "parse/code.py": "x = 1",
        },
    )
    out = tmp_path / "out"
    convert_licenses.collect(_installed(tmp_path / "site"), SUPPLIED, out)
    base = out / "packages" / "pypdfium2-5.15.2"
    assert (base / "licenses/BUILD_LICENSES/freetype.txt").read_text() == "ftl"
    assert (base / "licenses/LICENSES/Apache-2.0.txt").read_text() == "apache"
    assert (base / "parse/cmap/LICENSE.md").read_text() == "adobe"
    assert not list(out.rglob("code.py"))
    assert "pypdfium2 5.15.2" in (out / "INDEX.txt").read_text()


def test_a_wheel_without_a_text_gets_the_one_read_in_its_source(tmp_path: Path) -> None:
    _package(tmp_path / "site", "latex2mathml", "3.81.1", {})
    out = tmp_path / "out"
    convert_licenses.collect(_installed(tmp_path / "site"), SUPPLIED, out)
    text = out / "packages" / "latex2mathml-3.81.1" / "latex2mathml-MIT.txt"
    assert "Ronie Martinez" in text.read_text()


@pytest.mark.parametrize(("name", "version"), [("unknown", "1.0"), ("latex2mathml", "4.0")])
def test_a_package_without_any_text_stops_the_build(
    tmp_path: Path, name: str, version: str
) -> None:
    _package(tmp_path / "site", name, version, {})
    with pytest.raises(SystemExit, match=f"{name} {version}"):
        convert_licenses.collect(_installed(tmp_path / "site"), SUPPLIED, tmp_path / "out")


@pytest.mark.parametrize("alone", ["AUTHORS", "NOTICE.txt", "THIRDPARTY.md"])
def test_a_list_of_authors_or_a_notice_is_no_licence_text(tmp_path: Path, alone: str) -> None:
    """Review M5 RA8-18."""
    _package(tmp_path / "a", "unknown", "1.0", {f"INFO/licenses/{alone}": "Ada"})
    with pytest.raises(SystemExit, match="unknown 1.0"):
        convert_licenses.collect(_installed(tmp_path / "a"), SUPPLIED, tmp_path / "out")
    _package(tmp_path / "b", "kernels", "0.19.3", {f"INFO/licenses/{alone}": "Ada"})
    convert_licenses.collect(_installed(tmp_path / "b"), SUPPLIED, tmp_path / "out")
    kept = {p.name for p in (tmp_path / "out/packages/kernels-0.19.3").rglob("*") if p.is_file()}
    assert kept == {alone, "Apache-2.0.txt"}


def test_what_is_no_package_is_there_too(tmp_path: Path) -> None:
    _package(tmp_path / "site", "docling", "1", {"INFO/LICENSE": "mit"})
    out = tmp_path / "out"
    convert_licenses.collect(_installed(tmp_path / "site"), SUPPLIED, out)
    index = (out / "INDEX.txt").read_text()
    for name in ("Tesseract", "Leptonica", "tessdata_fast", "oneMKL"):
        assert name in index
    assert (
        "Intel Simplified Software License"
        in (out / "besides" / "onemkl-Intel-Simplified.txt").read_text()
    )
    for model in docling_models.MODELS:
        assert f"{model.repository} at {model.revision}" in index
    assert "The FreeType Project (www.freetype.org)" in index
    assert "Independent JPEG Group" in index


def test_every_supplied_text_is_used() -> None:
    used = set(convert_licenses.SUPPLIED.values())
    used |= {text for besides in convert_licenses.BESIDES for text in besides.texts}
    assert used == {path.name for path in SUPPLIED.iterdir()}


def test_the_notice_names_them() -> None:
    notice = " ".join((REPOSITORY / "NOTICE").read_text(encoding="utf-8").split())
    for sentence in convert_licenses.ACKNOWLEDGEMENTS:
        assert sentence in notice
    for besides in convert_licenses.BESIDES:
        assert besides.name in notice
    assert "/app/licenses/convert" in notice

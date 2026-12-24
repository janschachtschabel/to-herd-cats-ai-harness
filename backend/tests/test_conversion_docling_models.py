"""The models Docling needs, pinned (plan M5 rest, decision 13, task 8): two of them,
each file by its size and hash at one commit, each under Apache-2.0, in the folders
Docling looks in; `missing` says what the role `convert` cannot start without."""

import json
import re
from pathlib import Path

from app.modules.conversion.docling_models import FOLDER, MANIFEST, MODELS, manifest, missing


def _put(root: Path) -> None:
    for model in MODELS:
        for file in model.files:
            target = root / model.folder / file.path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("wb") as made:
                made.truncate(file.size)
    (root / MANIFEST).write_text(json.dumps(manifest()), encoding="utf-8")


def test_each_model_is_pinned_by_commit_and_each_file_by_its_hash() -> None:
    assert FOLDER == "docling"
    assert [m.folder for m in MODELS] == [
        "docling-project--docling-layout-heron",
        "docling-project--TableFormerV2",
    ]
    for model in MODELS:
        assert re.fullmatch(r"[0-9a-f]{40}", model.revision)
        assert model.licence == "apache-2.0"
        assert {"README.md", "config.json", "model.safetensors"} <= {f.path for f in model.files}
        for file in model.files:
            assert bool(file.sha256) != bool(file.blob) and file.size > 0
            assert re.fullmatch(r"[0-9a-f]{64}|[0-9a-f]{40}", file.sha256 or file.blob or "")


def test_nothing_is_missing_once_every_file_and_the_manifest_are_there(tmp_path: Path) -> None:
    assert missing(tmp_path / "docling")
    _put(tmp_path)
    assert missing(tmp_path) == []


def test_a_file_gone_cut_or_of_another_revision_is_missing(tmp_path: Path) -> None:
    _put(tmp_path)
    layout = tmp_path / MODELS[0].folder / "model.safetensors"
    with layout.open("r+b") as file:
        file.truncate(10)
    assert missing(tmp_path) == [f"{MODELS[0].folder}/model.safetensors"]
    layout.unlink()
    assert missing(tmp_path) == [f"{MODELS[0].folder}/model.safetensors"]
    _put(tmp_path)
    (tmp_path / MANIFEST).write_text('{"another": "revision"}', encoding="utf-8")
    assert missing(tmp_path) == [MANIFEST]
    (tmp_path / MANIFEST).write_text("[", encoding="utf-8")
    assert missing(tmp_path) == [MANIFEST]

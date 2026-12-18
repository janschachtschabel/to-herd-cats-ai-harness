"""Review of M5 rest Task 1 (findings RA1-<n>): proofs that fail until fixed."""

from pathlib import Path

import pytest

from app.modules.conversion import bounded, transport


def test_ra1_1_the_transport_refuses_deeply_nested_json_as_any_other_answer() -> None:
    """RA1-1: `load` „lehnt alles ab, was nicht genau {text, truncated} ist“; an
    answer nested deeper than the JSON reader's stack leaves as RecursionError."""
    with pytest.raises(transport.TransportError):
        transport.load(b"[" * 200_000, max_chars=10)


async def test_ra1_1_a_child_answering_deeply_nested_json_is_too_costly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RA1-1: decision 7, „jede andere Antwort `TooCostly`“."""
    monkeypatch.setattr(bounded, "CHILD", "tests.support.review_conversion_children")
    path = tmp_path / "datei"
    path.write_bytes(b"deep")
    with pytest.raises(bounded.TooCostly):
        await bounded.convert_bounded(path, "text/plain", cpu_seconds=5)

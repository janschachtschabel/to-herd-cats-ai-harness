"""The conversion measurement's pure parts (plan M5 rest Task 7): the files it makes,
the targets fixed beforehand and how a run is judged, and the child's peak as one
process measures it."""

import hashlib
from pathlib import Path

import pytest

from app.modules.conversion.registry import IN_A_CHILD
from scripts import measure_conversion as measure


def test_the_targets_are_the_plans() -> None:
    assert measure.FILES == 200
    assert measure.FILE_BYTES == 200 * 1024
    assert measure.TARGETS == {
        "seconds": 120.0,
        "worker_growth_mib": 50.0,
        "child_peak_mib": 300.0,
        "failed": 0.0,
    }


def test_the_files_are_200_of_200_kib_each_of_a_converted_type() -> None:
    made = [measure.file_of(n) for n in range(measure.FILES)]
    assert len(made) == 200
    assert {len(f.data) for f in made} == {200 * 1024}
    assert {f.mime for f in made} == {"text/plain", "text/markdown", "text/csv", "text/html"}
    assert {f.mime for f in made} <= set(IN_A_CHILD)
    assert len({hashlib.sha256(f.data).digest() for f in made}) == 200  # no blob shared
    assert len({f.name for f in made}) == 200


def test_a_run_within_every_target_misses_nothing() -> None:
    values = {"seconds": 80.0, "worker_growth_mib": 12.0, "child_peak_mib": 60.0, "failed": 0.0}
    assert measure.misses(values) == []


@pytest.mark.parametrize("name", ["seconds", "worker_growth_mib", "child_peak_mib", "failed"])
def test_a_value_beyond_its_target_is_a_miss(name: str) -> None:
    values = {"seconds": 80.0, "worker_growth_mib": 12.0, "child_peak_mib": 60.0, "failed": 0.0}
    values[name] = measure.TARGETS[name] + 1
    assert measure.misses(values) == [name]


def test_a_value_left_out_is_a_miss() -> None:
    assert measure.misses({"seconds": 1.0}) == ["worker_growth_mib", "child_peak_mib", "failed"]


def test_the_child_peak_is_measured_on_a_real_child(tmp_path: Path) -> None:
    sample = measure.file_of(3)  # the HTML
    path = tmp_path / sample.name
    path.write_bytes(sample.data)
    peak = measure.child_peak_mib(path, sample.mime)
    assert 5.0 < peak < 1024.0

"""Sealed archives (`ops/sealing.py`): what goes to a foreign place opens only with the
recovery key, every change of the file is noticed, and any stretch reads alone."""

import io
import os
import stat
from pathlib import Path

import pytest

from app.core.clock import SYSTEM_CLOCK
from app.core.config import get_settings
from app.ops import sealing
from app.ops.cli import run
from app.ops.sealing import CHUNK, HEADER_BYTES, TAG, Damaged, KeyInvalid, Opener, Sealed, WrongKey

SIZES = [0, 1, CHUNK - 1, CHUNK, CHUNK + 1, 3 * CHUNK]


def sealed(data: bytes, key: bytes) -> bytes:
    made = Sealed(io.BytesIO(data), len(data), key)
    whole = made.read_at(0, made.size + 5)
    assert len(whole) == made.size == sealing.sealed_size(len(data))
    return whole


def opened(data: bytes, key: bytes, step: int = 700_001) -> bytes:
    opener = Opener(key)
    parts = [opener.feed(data[i : i + step]) for i in range(0, len(data), step)]
    return b"".join(parts) + opener.finish()


@pytest.fixture
def key() -> bytes:
    return sealing.parse_key(sealing.new_key())


@pytest.mark.parametrize("size", SIZES)
def test_what_is_sealed_opens_again(key: bytes, size: int) -> None:
    data = os.urandom(size)
    whole = sealed(data, key)
    assert opened(whole, key) == data
    assert sealing.plain_size(len(whole)) == size
    if size > 64:
        assert data[:64] not in whole


def test_any_stretch_reads_as_in_the_whole(key: bytes) -> None:
    data = os.urandom(2 * CHUNK + 77)
    made = Sealed(io.BytesIO(data), len(data), key)
    whole = made.read_at(0, made.size)
    edge = HEADER_BYTES + CHUNK + TAG
    for start in (0, 1, HEADER_BYTES - 1, HEADER_BYTES, edge - 1, edge, made.size - 1, made.size):
        for length in (1, 40, CHUNK + 100):
            assert made.read_at(start, length) == whole[start : start + length]


def test_every_change_is_noticed(key: bytes) -> None:
    whole = sealed(os.urandom(2 * CHUNK + 9), key)
    step = CHUNK + TAG
    first, second = whole[HEADER_BYTES : HEADER_BYTES + step], whole[HEADER_BYTES + step :][:step]
    rest = whole[HEADER_BYTES + 2 * step :]
    flipped = bytearray(whole)
    flipped[HEADER_BYTES + 5] ^= 1
    salted = bytearray(whole)
    salted[HEADER_BYTES - 1] ^= 1
    for changed in (
        bytes(flipped),
        bytes(salted),
        whole[:-1],
        whole[: -9 - TAG],  # cut at a chunk's end: still not the last chunk
        whole + b"x",
        whole[:HEADER_BYTES] + second + first + rest,
        b"PK" + whole[2:],
        whole[: HEADER_BYTES - 1],
        b"",
    ):
        with pytest.raises(Damaged):
            opened(changed, key)


def test_a_wrong_key_is_told_from_damage(key: bytes) -> None:
    other = sealing.parse_key(sealing.new_key())
    with pytest.raises(WrongKey):
        opened(sealed(b"content", key), other)


def test_two_copies_of_one_archive_differ(key: bytes) -> None:
    assert sealed(b"same", key) != sealed(b"same", key)


def test_a_key_is_read_as_people_write_it() -> None:
    text = sealing.new_key()
    assert len(text.split("-")) == 8
    key = sealing.parse_key(text)
    assert sealing.parse_key(text.lower().replace("-", " ")) == key
    misread = text.replace("O", "0").replace("I", "1").replace("B", "8")
    assert sealing.parse_key(f"  {misread}\n") == key


@pytest.mark.parametrize("text", ["", "ABCD", "ä" * 32, "A" * 40, "!" * 32])
def test_no_key_is_refused(text: str) -> None:
    with pytest.raises(KeyInvalid):
        sealing.parse_key(text)


@pytest.mark.parametrize("size", [0, 31, HEADER_BYTES, HEADER_BYTES + CHUNK + TAG + 3])
def test_a_size_no_sealed_file_has(size: int) -> None:
    with pytest.raises(Damaged):
        sealing.plain_size(size)


async def test_decrypt_on_the_command_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    text = sealing.new_key()
    data = os.urandom(CHUNK + 5)
    copy, out = tmp_path / "herd.tar.enc", tmp_path / "herd.tar"
    copy.write_bytes(sealed(data, sealing.parse_key(text)))

    async def decrypt(typed: str) -> int:
        monkeypatch.setattr("sys.stdin", io.StringIO(typed + "\n"))
        command = ["backup", "decrypt", str(copy), "--out", str(out)]
        return await run(command, get_settings(), SYSTEM_CLOCK)

    assert await decrypt(sealing.new_key()) == 1
    assert capsys.readouterr().out.strip().endswith("sealing.key_wrong")
    assert not out.exists()  # nothing half-written stays
    assert not out.with_name(f".{out.name}.part").exists()

    assert await decrypt(text.lower()) == 0
    assert out.read_bytes() == data
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    printed = capsys.readouterr()
    assert text not in printed.out + printed.err

    out.write_bytes(b"mine")
    assert await decrypt(text) == 1  # never over a file that is there
    assert out.read_bytes() == b"mine"

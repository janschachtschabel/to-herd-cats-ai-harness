"""The setup code (plan Einrichtungsassistent, decision 4): derived from
`HERD_SECRET_KEY` and the row's nonce, never stored; 100 bits as four groups of five
base32 letters; compared after normalising, in constant time."""

import hmac

import pytest

from app.modules.setup import code

KEY = "k" * 48
NONCE = bytes(range(16))
# Computed once from KEY and NONCE and written down: the derivation must never change
# while an installation waits to be set up (every start and node prints the same code).
VECTOR = "KJU5B-NCGP4-NGMVR-SFN3Y"


def test_a_fixed_key_and_nonce_give_a_fixed_code() -> None:
    assert code.setup_code(KEY, NONCE) == VECTOR


def test_the_code_has_four_groups_of_five_base32_letters() -> None:
    shown = code.setup_code(KEY, NONCE)
    groups = shown.split("-")
    assert [len(g) for g in groups] == [5, 5, 5, 5]
    assert set("".join(groups)) <= set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")


def test_another_nonce_or_key_gives_another_code() -> None:
    first = code.setup_code(KEY, NONCE)
    assert code.setup_code(KEY, bytes(16)) != first
    assert code.setup_code("j" * 48, NONCE) != first


def test_matching_ignores_case_spaces_and_dashes() -> None:
    shown = code.setup_code(KEY, NONCE)
    plain = shown.replace("-", "")
    for given in (shown, shown.lower(), plain, f" {plain[:10]} {plain[10:]} ", plain.lower()):
        assert code.matches(given, shown), given
    assert not code.matches(plain[:-1] + ("A" if plain[-1] != "A" else "B"), shown)
    assert not code.matches("", shown)
    assert not code.matches("ä" * 20, shown)  # no error for what is not ASCII


def test_matching_compares_in_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[bytes, bytes]] = []
    real = hmac.compare_digest

    def counting(a: bytes, b: bytes) -> bool:
        calls.append((a, b))
        return real(a, b)

    monkeypatch.setattr(code.hmac, "compare_digest", counting)
    shown = code.setup_code(KEY, NONCE)
    assert code.matches(shown.lower(), shown)
    assert not code.matches("AAAAA", shown)
    assert len(calls) == 2

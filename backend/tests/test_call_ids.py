"""Tool call ids unique within one answer (`runtime/call_ids.py`, audit AU4-2)."""

from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart

from app.runtime.call_ids import distinct


def _ids(message: ModelResponse) -> list[str]:
    return [p.tool_call_id for p in message.parts if isinstance(p, ToolCallPart)]


def _answer(*ids: str) -> ModelResponse:
    calls = [ToolCallPart("t", {"n": n}, tool_call_id=i) for n, i in enumerate(ids)]
    return ModelResponse(parts=[TextPart("x"), *calls], model_name="m")


def test_ids_of_their_own_stay() -> None:
    message = _answer("a", "b")
    assert distinct(message) is message


def test_a_repeated_id_gets_one_no_other_call_has() -> None:
    message = distinct(_answer("a", "a", "a-2", "a"))
    assert _ids(message) == ["a", "a-3", "a-2", "a-4"]
    assert message.model_name == "m"
    assert [p.args for p in message.parts if isinstance(p, ToolCallPart)] == [
        {"n": n} for n in range(4)
    ]


def test_a_numbered_id_still_fits_its_column() -> None:
    assert [len(i) <= 200 for i in _ids(distinct(_answer("x" * 200, "x" * 200)))] == [True, True]


def test_an_id_longer_than_is_stored_becomes_a_short_one_of_its_own() -> None:
    long = ["y" * 300, "y" * 301, "y" * 300]
    first = _ids(distinct(_answer(*long)))
    assert len(set(first)) == 3 and all(len(i) <= 200 for i in first)
    assert _ids(distinct(_answer(*long))) == first  # the same again after a lost worker

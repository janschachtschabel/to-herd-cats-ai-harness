"""TEMPORARY: which question the real model answers best (removed in the next commit)."""

import os
from pathlib import Path

import pytest

from app.demo.pages import TEXTS
from app.modules.search import chunks, embedder

DIRECTORY = os.environ.get("HERD_TEST_EMBEDDING_MODEL_DIR")
pytestmark = pytest.mark.skipif(not DIRECTORY, reason="HERD_TEST_EMBEDDING_MODEL_DIR not set")

DE = """Was muss ich vor meinen Ferien erledigen?
Was ist zu tun, wenn ich Ferien machen will?
Wie melde ich meine Ferien an?
Wie bekomme ich frei?
Wie viel Freizeit steht mir zu?
Was muss ich beachten, wenn ich freie Zeit nehmen möchte?
Ich will in die Ferien fahren, was ist vorher zu organisieren?
Ferien nehmen: Regeln und was vorher zu organisieren ist
Wen muss ich fragen, bevor ich ein paar Wochen frei nehme?
Welche Regeln gelten für Ferien und freie Tage?
Ferienregelung für Mitarbeitende
Was muss geregelt sein, bevor ich ein paar freie Tage nehme?
Freie Tage nehmen: Was muss ich vorher mit den Kollegen klären?
Wer springt ein, wenn ich Ferien mache?
Ferien planen und die Arbeit an Kollegen weitergeben
Wie plane ich meine Ferien mit den Kollegen?""".split("\n")
EN = """I want time off: what do I sort out with my colleagues first?
What should I arrange before my holidays?
How do I take a vacation, and who covers for me?
Vacation rules: what do I have to arrange first?
What do I have to settle before I take a few days off?""".split("\n")


def test_probe() -> None:
    loaded = embedder.load(Path(str(DIRECTORY)))
    assert loaded is not None
    lines = []
    for locale, questions in (("de", DE), ("en", EN)):
        texts = TEXTS[locale]  # type: ignore[index]
        bodies = ((texts.leave_title, texts.leave), (texts.note_name, texts.note))
        vectors = [
            loaded.embed(chunks.split(chunks.source_text(title, body)), query=False)
            for title, body in bodies
        ]
        for question in questions:
            (asked,) = loaded.embed([question], query=True)
            best = [
                max(sum(x * y for x, y in zip(asked, v, strict=True)) for v in found)
                for found in vectors
            ]
            lines.append(f"PROBE {locale} {best[0]:.3f} {best[1]:.3f} {question}")
    raise AssertionError("\n" + "\n".join(lines))

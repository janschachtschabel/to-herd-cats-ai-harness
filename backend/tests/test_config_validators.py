"""The settings are one class put together from several: a validator of one part must not
hide another part's by its name (then a setting left empty is no longer "off")."""

from collections import defaultdict

import pytest

from app.core.config import Settings
from app.modules.search import model_install


def test_no_part_of_the_settings_hides_the_validator_of_another() -> None:
    defined: dict[str, list[str]] = defaultdict(list)
    for part in Settings.__mro__:
        if not part.__module__.startswith("app."):
            continue
        own = part.__dict__["__pydantic_decorators__"]
        for name in {**own.field_validators, **own.model_validators}:
            if name in part.__dict__:
                defined[name].append(part.__name__)
    assert defined
    assert {name: parts for name, parts in defined.items() if len(parts) > 1} == {}


def test_empty_paths_are_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    """Compose passes `HERD_MODEL_DIR: ${HERD_MODEL_DIR:-}`: set, but empty."""
    monkeypatch.setenv("HERD_MODEL_DIR", "")
    monkeypatch.setenv("HERD_DATABASE_SSLROOTCERT", "")
    monkeypatch.setenv("HERD_ROLE", "all")
    settings = Settings()
    assert settings.model_dir is None
    assert settings.database_sslrootcert is None
    assert model_install.offered(settings)

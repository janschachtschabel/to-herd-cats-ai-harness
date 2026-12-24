"""Setup wizard settings (plan Einrichtungsassistent, decision 13): `HERD_SETUP_*`. A
part of `Settings` (`config.py` inherits it); `get_settings()` stays the one source.
"""

from pydantic_settings import BaseSettings


class SetupSettings(BaseSettings):
    # Whether a fresh installation (nobody exists yet) may be set up in the browser with
    # the one-time code from the log of the app container (`modules/setup`); off, the
    # wizard never opens and its writing routes answer 404 (API only; Compose and the
    # chart, not the Docker server stack, where it is the simplest way in).
    setup_enabled: bool = True

"""Demo settings (plan Schlusspaket decision 9): `HERD_DEMO_*`, each with a default. A
part of `Settings` (`config.py` inherits it); `get_settings()` stays the one source.
"""

from pydantic_settings import BaseSettings


class DemoSettings(BaseSettings):
    # Whether an owner may load the demo data from the administration ("Sicherung",
    # `app/demo/router.py`); off, the section is gone and its routes answer 404
    # `backup.not_found` (API only; Compose and the chart, not the Docker server stack).
    demo_enabled: bool = True

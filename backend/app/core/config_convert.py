"""Conversion settings (plan M5 rest, decision 11): `HERD_CONVERT_*`, each with a default
and none required, read by the worker's conversion loop (`worker/conversion.py`);
`HERD_CONVERT_DOCLING` (task 8) by whoever queues a file: the API and the worker.
A part of `Settings` (`config.py` inherits it); `get_settings()` stays the one source.
"""

from pydantic import Field
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class ConvertSettings(BaseSettings):
    # The largest attachment the worker converts to Markdown; a larger one fails as
    # `conversion.too_large` before its file is read (worker).
    convert_max_bytes: int = Field(default=5 * MIB, ge=64 * 1024, le=25 * MIB)
    # The CPU seconds one conversion's child process may spend (its wall time is
    # twice that); beyond, it fails as `conversion.too_costly` (worker).
    convert_cpu_seconds: int = Field(default=20, ge=1, le=300)
    # Queue PDF, DOCX, XLSX and PPTX attachments too, in a lane of their own that no
    # worker of this release serves (`conversion/lanes.py`): they wait (API and worker).
    convert_docling: bool = False

"""Conversion settings (plan M5 rest, decision 11): `HERD_CONVERT_*`, each with a default
and none required, read by the worker's conversion loop (`worker/conversion.py`);
`HERD_CONVERT_DOCLING` (task 8) by whoever queues a file: the API and the worker; the
other `HERD_CONVERT_DOCLING_*` and `HERD_CONVERT_OCR` by the role `convert` alone.
A part of `Settings` (`config.py` inherits it); `get_settings()` stays the one source.
"""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

MIB = 1024 * 1024


class ConvertSettings(BaseSettings):
    # The largest attachment the worker converts to Markdown; a larger one fails as
    # `conversion.too_large` before its file is read (worker).
    convert_max_bytes: int = Field(default=5 * MIB, ge=64 * 1024, le=25 * MIB)
    # The CPU seconds one conversion's child process may spend (its wall time is
    # twice that); beyond, it fails as `conversion.too_costly` (worker).
    convert_cpu_seconds: int = Field(default=20, ge=1, le=300)
    # Queue PDF, DOCX, XLSX and PPTX attachments too, in the lane the role `convert`
    # works off (`conversion/lanes.py`); without that role they wait (API and worker).
    convert_docling: bool = False
    # The interpreter of Docling's own environment (`backend/convert`); the image of the
    # role `convert` sets it, no other image holds one.
    convert_docling_python: Path | None = None
    # The longest one file may take (wall time), its child's address space, and the
    # largest file taken; beyond, `conversion.too_costly` or `conversion.too_large`.
    convert_docling_seconds: int = Field(default=300, ge=30, le=3600)
    convert_docling_memory_mb: int = Field(default=4096, ge=2048, le=32_768)
    convert_docling_max_bytes: int = Field(default=25 * MIB, ge=64 * 1024, le=100 * MIB)
    # Read a PDF's pages without text, or with hardly any over a picture, by OCR, in the
    # container (Tesseract, German and English). Off: a scan ends as `conversion.empty`.
    convert_ocr: bool = True

    @field_validator("convert_docling_python", mode="before")
    @classmethod
    def _no_interpreter(cls, value: object) -> object:
        return None if value == "" else value

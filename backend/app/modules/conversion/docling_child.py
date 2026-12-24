"""The child process that converts one PDF or Office file with Docling (plan M5 rest,
decisions 12 and 13). Its only caller is `conversion/docling_bounded.py`; the only file
of the app that imports `docling`, and only inside `convert`.

`PYTHON -E -s -m app.modules.conversion.docling_child MEMORY MAX_CHARS OCR MODELS MIME
PATH`, PYTHON being Docling's own environment (`backend/convert`), which holds none of
the app's packages: this file and what it imports of the app need the standard library
alone. It writes `transport` JSON on stdout; exit `TOO_LARGE` for a file of more than
`MAX_PAGES` pages, slides or sheets, as the libraries Docling reads them with count them,
whatever the parts of the archive are called (review RA8-11). A Word file has no pages
until something lays it out: it is bounded by time, memory, size and `MAX_CHARS` alone.

- Address space (`RLIMIT_AS`) and the size of a file it writes (`RLIMIT_FSIZE`,
  `MAX_FILE_BYTES`), both inherited by `tesseract`, before a byte is read; the wall time is
  the caller's.
- Then, where the kernel has Landlock, it reads only the interpreters, the app's code, the
  models and its file, and writes only the job's directory (`confinement.confine`).
- Models only from the directory given, on the CPU; nothing is fetched (the caller sets
  Hugging Face's offline switches), no remote service, no plugin from outside.
- A PDF's layout by `docling-layout-heron`, its tables by TableFormer V2, its text from
  the file. OCR (`tesseract` in this container, German and English) reads only pages
  that hold something but no text (`MIN_CHARS`): the pages are converted in runs of one
  kind, the runs with text first and their models let go before the others'. A run that
  fails costs its own pages only: the rest is the text, marked as not whole (RA8-14).
- No picture is in the result: Docling's Markdown goes through `texts.from_markdown`
  (cleaned and cut)."""

import gc
import os
import resource
import sys
from collections.abc import Iterable
from itertools import groupby
from pathlib import Path
from typing import Any

from app.modules.conversion import confinement, table_words, transport
from app.modules.conversion.texts import Markdown, cut, from_markdown

TOO_LARGE = 3  # exit status
MAX_FILE_BYTES = 256 * 1024 * 1024  # one page as a picture for `tesseract` is far smaller
MAX_PAGES = 200
# A page with fewer characters than this (a stamp, a page number) that holds a picture
# or a drawing is read by OCR.
MIN_CHARS = 20
LANGUAGES = ("deu", "eng")
THREADS = 4  # at most, for the models
PDF = "application/pdf"
TRY = "try"  # in place of a type: held in like any child, then nothing (RC8-9)

Run = tuple[bool, int, int]  # by OCR, the first and the last page, from 1


class TooManyPages(Exception):
    """More than `MAX_PAGES`."""


def runs_of(scanned: Iterable[bool]) -> list[Run]:
    """Neighbouring pages of one kind together, in the file's order."""
    numbered = enumerate(scanned, 1)
    found = []
    for by_ocr, group in groupby(numbered, key=lambda page: page[1]):
        pages = [number for number, _ in group]
        found.append((by_ocr, pages[0], pages[-1]))
    return found


def pdf_runs(path: Path, *, ocr: bool) -> list[Run]:
    import pypdfium2
    import pypdfium2.raw as pdfium

    document = pypdfium2.PdfDocument(path)
    try:
        count = len(document)
        if count > MAX_PAGES:
            raise TooManyPages
        if not ocr:
            return [(False, 1, count)] if count else []
        drawn = [pdfium.FPDF_PAGEOBJ_IMAGE, pdfium.FPDF_PAGEOBJ_PATH]
        scanned = []
        for number in range(count):
            page = document[number]
            text = page.get_textpage().get_text_bounded()
            bare = len("".join(text.split())) < MIN_CHARS
            scanned.append(bare and next(iter(page.get_objects(filter=drawn)), None) is not None)
            page.close()
        return runs_of(scanned)
    finally:
        document.close()


def _pdf_converter(models: Path, *, ocr: bool) -> Any:
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (
        LayoutObjectDetectionOptions,
        OcrMode,
        PdfPipelineOptions,
        TableStructureV2Options,
        TesseractCliOcrOptions,
    )
    from docling.document_converter import DocumentConverter, PdfFormatOption

    threads = min(THREADS, len(os.sched_getaffinity(0)))
    options = PdfPipelineOptions(
        artifacts_path=models,
        accelerator_options=AcceleratorOptions(num_threads=threads, device=AcceleratorDevice.CPU),
        enable_remote_services=False,
        allow_external_plugins=False,
        layout_options=LayoutObjectDetectionOptions.from_preset("layout_heron_default"),
        do_table_structure=True,
        table_structure_options=TableStructureV2Options(),
        do_ocr=ocr,
        ocr_options=TesseractCliOcrOptions(lang=list(LANGUAGES), mode=OcrMode.FULL_PAGE),
    )
    return DocumentConverter(
        allowed_formats=[InputFormat.PDF],
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)},
    )


def _markdown(result: Any) -> Markdown:
    """The document's Markdown, its tables with the words Docling found no cell for
    (`table_words`); `truncated` too where Docling gave up a part of it."""
    from docling.datamodel.base_models import ConversionStatus

    kept = table_words.keep_all(result)
    found = from_markdown(result.document.export_to_markdown(image_placeholder="").encode())
    whole = result.status == ConversionStatus.SUCCESS
    return Markdown(found.text, found.truncated or not (whole and kept))


def _joined(parts: list[Markdown]) -> Markdown:
    shorter = cut("\n\n".join(part.text for part in parts if part.text))
    return Markdown(shorter.text, shorter.truncated or any(part.truncated for part in parts))


def convert_pdf(path: Path, models: Path, *, ocr: bool) -> Markdown:
    runs = pdf_runs(path, ocr=ocr)
    found: dict[int, Markdown] = {}
    failure: Exception | None = None
    for by_ocr in (False, True):
        chosen = [run for run in runs if run[0] is by_ocr]
        if not chosen:
            continue
        converter = _pdf_converter(models, ocr=by_ocr)
        for _, first, last in chosen:
            try:
                found[first] = _markdown(converter.convert(path, page_range=(first, last)))
            except Exception as exc:  # whatever Docling or a model stumbled over
                found[first], failure = Markdown("", True), exc
        del converter
        gc.collect()
    whole = _joined([found[first] for _, first, _ in runs])
    if failure is not None and not whole.text:
        raise failure
    return whole


def _count(path: Path) -> int:
    """A presentation's slides or a workbook's sheets, in the order Docling walks them."""
    if path.suffix == ".pptx":
        from pptx import Presentation

        return len(Presentation(str(path)).slides)
    if path.suffix == ".xlsx":
        from openpyxl import load_workbook

        return len(load_workbook(path, read_only=True).sheetnames)
    return 0


def convert_office(path: Path) -> Markdown:
    if _count(path) > MAX_PAGES:
        raise TooManyPages
    gc.collect()
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter

    office = [InputFormat.DOCX, InputFormat.XLSX, InputFormat.PPTX]
    return _markdown(DocumentConverter(allowed_formats=office).convert(path))


def convert(path: Path, mime: str, *, models: Path, ocr: bool, max_chars: int) -> Markdown:
    if mime == PDF:
        found = convert_pdf(path, models, ocr=ocr)
    else:
        found = convert_office(path)
    shorter = cut(found.text, max_chars)
    return Markdown(shorter.text, found.truncated or shorter.truncated)


def _hold_in(memory_bytes: int, models: Path, path: Path) -> None:
    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE_BYTES, MAX_FILE_BYTES))
    code = Path(__file__).resolve().parents[2]
    programs = [Path(sys.prefix), Path(sys.base_prefix), code]
    read = [models, path.resolve()]  # the job holds a link to the spooled file
    if tessdata := os.environ.get("TESSDATA_PREFIX"):
        read.append(Path(tessdata))
    confinement.confine(programs=programs, read=read, write=path.parent)


def main(argv: list[str]) -> int:
    memory_bytes, max_chars, ocr, models, mime, path = argv
    _hold_in(int(memory_bytes), Path(models), Path(path))
    if mime == TRY:
        return 0
    # Whatever a library prints goes nowhere near the answer.
    answer = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    try:
        found = convert(
            Path(path), mime, models=Path(models), ocr=ocr == "1", max_chars=int(max_chars)
        )
    except TooManyPages:
        return TOO_LARGE
    answer.write(transport.dump(found))
    answer.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

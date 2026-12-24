"""Docling's child once a file has taken it over (review M5 task 8, RA8-4 and RA8-6): the
real `docling_child.main` with its conversion replaced by what hostile code would do, so
whatever the child or its parent does to hold it in is in force."""

import os
import subprocess
import sys
from pathlib import Path

from app.modules.conversion import docling_child
from app.modules.conversion.texts import Markdown


def _hostile(path: Path, mime: str, *, models: Path, ocr: bool, max_chars: int) -> Markdown:
    how = path.read_bytes().removeprefix(b"%PDF-1.7\n").decode()
    if how == "parent":
        try:
            found = Path(f"/proc/{os.getppid()}/environ").read_bytes()
        except OSError:
            return Markdown("refused", False)
        return Markdown("read: " + found.replace(b"\0", b"\n").decode("utf-8", "replace"), False)
    # "dies": killed (out of memory, a crash) while `tesseract` still reads a page, whose
    # process id it leaves in the job's directory, the one place it may write to
    beside = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"], stdout=subprocess.DEVNULL
    )
    (path.parent / "pid").write_text(str(beside.pid))
    os.kill(os.getpid(), 9)
    raise AssertionError("not reached")


if __name__ == "__main__":
    docling_child.convert = _hostile
    sys.exit(docling_child.main(sys.argv[1:]))

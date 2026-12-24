"""Stand-ins for Docling's child (`conversion/docling_child.py`) that misbehave on
purpose, for the bounds around it (`test_conversion_docling_bounded.py`, the loop's lane):
started in place of the real child with its arguments; what it does is the file's text.
They convert nothing and prove nothing about Docling (`test_conversion_docling.py`)."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from app.modules.conversion import transport
from app.modules.conversion.docling_child import TOO_LARGE
from app.modules.conversion.texts import Markdown


def main(argv: list[str]) -> int:
    how = Path(argv[-1]).read_bytes().removeprefix(b"%PDF-1.7\n").decode("utf-8", "replace")
    text = "Umgewandelt"
    if how == "environment":
        text = json.dumps(dict(os.environ))
    elif how == "arguments":
        text = json.dumps(argv)
    elif how == "too large":
        return TOO_LARGE
    elif how == "exit":
        return 1
    elif how == "garbage":
        print("not json")
        return 0
    elif how.startswith("hang "):  # with a child of its own, as `tesseract` is Docling's
        beside = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        Path(how.removeprefix("hang ")).write_text(str(beside.pid))
        time.sleep(60)
    elif how.startswith("dies "):  # by itself (out of memory), while `tesseract` still reads
        beside = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"], stdout=subprocess.DEVNULL
        )
        Path(how.removeprefix("dies ")).write_text(str(beside.pid))
        os.kill(os.getpid(), signal.SIGKILL)
    elif how.startswith("leaves "):  # a session of its own, whose parent is gone at once
        apart = (
            "import os, subprocess, sys; subprocess.Popen([sys.executable, '-c',"
            ' "import os, pathlib, sys, time; pathlib.Path(sys.argv[1])'
            '.write_text(str(os.getpid())); time.sleep(60)", sys.argv[1]],'
            " start_new_session=True, stdout=subprocess.DEVNULL)"
        )
        said = how.removeprefix("leaves ")
        subprocess.run([sys.executable, "-c", apart, said], check=True)
        while not (Path(said).exists() and Path(said).read_text()):
            time.sleep(0.01)
    elif how == "empty":
        text = ""
    sys.stdout.buffer.write(transport.dump(Markdown(text, False)))
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

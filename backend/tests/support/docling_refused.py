"""Docling's real child on a kernel that knows Landlock and refuses one of its rules
(re-check of M5 task 8, RC8-9)."""

import sys

from app.modules.conversion import confinement, docling_child


def _refused(*args: object) -> None:
    raise OSError(22, "landlock_add_rule")


if __name__ == "__main__":
    confinement._allow = _refused
    sys.exit(docling_child.main(sys.argv[1:]))

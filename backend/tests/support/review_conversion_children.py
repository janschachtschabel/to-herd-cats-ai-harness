"""Stand-ins for the converter's child for the review of M5 rest Task 1
(`tests/test_review_m5_task1.py`): a child that answers what a subverted converter
could, chosen by the file's text."""

import sys


def main(argv: list[str]) -> int:
    with open(argv[-1], encoding="utf-8") as file:
        how = file.read()
    if how == "deep":  # JSON nested far deeper than the reader's stack
        answer = b"[" * 200_000
    elif how == "nul":
        answer = b'{"text":"a\\u0000b","truncated":false}'
    elif how == "surrogate":
        answer = b'{"text":"a\\ud800b","truncated":false}'
    else:
        return 2
    sys.stdout.buffer.write(answer)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

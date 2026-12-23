"""Every tracked file under src/samt is in the wheel.

Usage: git -c core.quotepath=off ls-files -z src/samt | python -I wheel_has_every_file.py dist/samt-X-py3-none-any.whl

stdin is git's NUL-separated list, read as bytes and decoded as UTF-8.
Found 2026-11-13: without `-z`, git quotes
a non-ASCII path ("src/samt/goldens/arabic_shop/\\331\\205..."), so the
four files of the arabic_shop golden never matched a wheel entry and the
check failed on every system. Exit 1 names each missing file.
"""

import sys
import zipfile


def missing(tracked: list[str], shipped: set[str]) -> list[str]:
    return [path for path in tracked if "samt/" + path.removeprefix("src/samt/") not in shipped]


def main(argv: list[str]) -> int:
    (wheel,) = argv
    shipped = set(zipfile.ZipFile(wheel).namelist())
    tracked = [path for path in sys.stdin.buffer.read().decode("utf-8").split("\0") if path]
    absent = missing(tracked, shipped)
    print(f"{len(tracked)} tracked files under src/samt; {len(absent)} not in the wheel")
    for path in absent:
        # The error line is ASCII-safe on any console's code page.
        print("::error::not in the wheel:", path.encode("ascii", "backslashreplace").decode("ascii"))
    return 1 if absent or not tracked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""The tag a release runs for is `v` + the version in pyproject.toml.

Usage: python -I release_tag.py TAG pyproject.toml

The release workflow passes the tag through
an environment variable, never by interpolating it into the script. Exit 1,
with one `::error::` line, when the tag is not `v` + the version, or the
version is not one PyPI should get from this repository: a final release
(`0.1.0`, `0.1.0.post1`) or a pre-release (`0.1.0rc1`, `0.1.0a2`,
`0.1.0.dev3`), in PEP 440's normal form, with no local part.

On success, `version=` and `prerelease=` are appended to the file
$GITHUB_OUTPUT names (printed as well, so a run's log shows them). A
pre-release goes to TestPyPI only; the `pypi` job runs for a final release.
"""

import os
import re
import sys
import tomllib

FINAL = re.compile(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*))*(\.post(0|[1-9][0-9]*))?")
PRE = re.compile(
    r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*))*"
    r"((a|b|rc)(0|[1-9][0-9]*))?"
    r"(\.post(0|[1-9][0-9]*))?"
    r"(\.dev(0|[1-9][0-9]*))?"
)


def judge(tag: str, version: str) -> tuple[str | None, bool]:
    """(the refusal, or None; whether the version is a pre-release)."""
    if tag != "v" + version:
        return f"the tag {tag!r} is not 'v' + pyproject's version {version!r}", False
    if FINAL.fullmatch(version):
        return None, False
    if PRE.fullmatch(version):
        return None, True
    return f"{version!r} is not a release or pre-release version in PEP 440's normal form", False


def main(argv: list[str]) -> int:
    tag, pyproject = argv
    with open(pyproject, "rb") as handle:
        version = tomllib.load(handle)["project"]["version"]
    refusal, prerelease = judge(tag, version)
    if refusal is not None:
        # ASCII on any console, whatever the tag holds.
        print("::error::" + refusal.encode("ascii", "backslashreplace").decode("ascii"))
        return 1
    lines = f"version={version}\nprerelease={'true' if prerelease else 'false'}\n"
    print(lines, end="")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(lines)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

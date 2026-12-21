"""What the package says about itself on PyPI (the plan, steps 4 and 5).

The license is MIT in the name of Omar Fahad (Q7, Q8): the SPDX text at the
root, declared in the PEP 639 form (`license` an expression, `license-files`
naming the file; no `License ::` classifier). The `package` job in CI checks
the same on the built wheel; these checks read the source and build nothing.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]

# The MIT License as the SPDX list has it, after its copyright line.
MIT_BODY = """\
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def test_the_license_file_is_the_mit_text_in_omar_fahads_name():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert text == "MIT License\n\nCopyright (c) 2026 Omar Fahad\n\n" + MIT_BODY


def test_pyproject_declares_the_license_in_the_spdx_form():
    assert PROJECT["license"] == "MIT"
    assert PROJECT["license-files"] == ["LICENSE"]
    assert not [c for c in PROJECT.get("classifiers", []) if c.startswith("License ::")]


def test_the_author_is_the_name_on_the_license():
    assert PROJECT["authors"] == [{"name": "Omar Fahad"}]


# --- step 5: what PyPI shows ----------------------------------------------------

REPOSITORY = "https://github.com/aiengomar/samt"


def test_the_description_is_the_first_line_and_not_uvs_placeholder():
    assert PROJECT["description"] == "Your coding agent says it is done. samt checks whether it really is."


def test_the_classifiers_claim_beta_and_only_the_python_ci_runs():
    classifiers = PROJECT["classifiers"]
    assert "Development Status :: 4 - Beta" in classifiers
    # A classifier is a claim: 3.13 and 3.14 join once CI has run them green.
    versions = [c for c in classifiers if c.startswith("Programming Language :: Python :: 3.")]
    assert versions == ["Programming Language :: Python :: 3.12"]
    assert PROJECT["requires-python"] == ">=3.12"


def test_every_link_points_at_the_repository():
    urls = PROJECT["urls"]
    assert set(urls) == {"Homepage", "Source", "Issues", "Documentation", "Launch notes"}
    assert all(url == REPOSITORY or url.startswith(REPOSITORY + "/") for url in urls.values())


def test_every_dependency_stops_below_its_next_major_version():
    # A stranger's install resolves from PyPI, not uv.lock: a new major
    # version of a dependency must not reach them on the day it ships.
    unbounded = [d for d in PROJECT["dependencies"] if "<" not in d]
    assert not unbounded, unbounded
    assert "keyring>=25,<26" in PROJECT["dependencies"]


def test_the_repository_ignores_what_samt_and_claude_code_keep_per_machine():
    # The security review of 2026-11-25: `.claude/settings.local.json` holds
    # this machine's paths once `samt hooks --install` writes a stop hook, and
    # it was ignored only by one developer's global git ignore. The repository
    # says it itself, for every clone.
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for kept_here in (".env", ".samt/", ".claude/settings.local.json"):
        assert kept_here in ignored, kept_here

"""README.md, the page a stranger reads first on GitHub and on PyPI
(the plan, step 7).

PyPI shows the README as the project page and resolves no relative link, so
every link and the picture are full `https://` addresses; each one into this
repository names a file that exists, and an anchor a heading of it. The
name's Arabic is pinned as bytes: three code points, in NFC, in a file that
decodes as strict UTF-8 with no byte-order mark.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
README = REPO / "README.md"
BLOB = "https://github.com/aiengomar/samt/blob/main/"
RAW = "https://raw.githubusercontent.com/aiengomar/samt/main/"

NAME = "سمت"
"""سمت: SEEN, MEEM, TEH; no article, no diacritics."""


def text() -> str:
    return README.read_bytes().decode("utf-8", errors="strict")


def links(markdown: str) -> list[str]:
    """Every Markdown link target, every `<img src>` and every `<source
    srcset>` in the page."""
    found = re.findall(r"\]\(([^)\s]+)\)", markdown)
    found += re.findall(r'<img\s[^>]*src="([^"]+)"', markdown)
    found += re.findall(r'<source\s[^>]*srcset="([^"]+)"', markdown)
    return found


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped but
    hyphens and underscores, spaces made hyphens."""
    words = heading.strip().lower()
    words = re.sub(r"[^\w\- ]", "", words)
    return words.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    headings = re.findall(r"^#{1,6} (.+?)\s*$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
    return {slug(heading) for heading in headings}


def test_the_readme_is_strict_utf8_with_no_byte_order_mark_and_in_nfc():
    raw = README.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    decoded = text()
    assert unicodedata.normalize("NFC", decoded) == decoded


def test_the_name_is_its_three_code_points():
    assert [f"U+{ord(ch):04X}" for ch in NAME] == ["U+0633", "U+0645", "U+062A"]
    assert f"*Samt* ({NAME}) is the Arabic root of" in text()
    assert NAME.encode("utf-8") in README.read_bytes()


def test_every_link_and_the_picture_are_full_https_addresses():
    found = links(text())
    assert found, "the README links nowhere"
    assert [link for link in found if not link.startswith("https://")] == []


def test_every_page_and_anchor_it_links_in_this_repository_exists():
    found = links(text())
    inside = [link for link in found if link.startswith((BLOB, RAW))]
    assert inside, "the README links nothing in this repository"
    for link in inside:
        path, _, anchor = link.removeprefix(BLOB).removeprefix(RAW).partition("#")
        target = REPO / path
        assert target.is_file(), link
        if anchor:
            assert anchor in anchors(target), link


def test_the_picture_is_textual_s_screenshot_of_the_window():
    picture = REPO / "docs" / "images" / "caught.svg"
    svg = picture.read_text(encoding="utf-8")
    assert svg.startswith("<svg ") and "Generated with Rich" in svg
    assert "CONTRADICTED" in svg
    # Made in a temporary folder: nothing of this machine's paths is in it.
    assert "Users" not in svg and "AppData" not in svg and "pytest-of" not in svg

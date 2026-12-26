"""The pages: every link and anchor works, every page can be reached from the readme and says where it is."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SKIP = {".git", ".venv", ".local", ".pytest_cache", "out", "out_cache"}
PAGES = sorted(p for p in ROOT.rglob("*.md") if not SKIP & set(p.relative_to(ROOT).parts) and not p.name.endswith(".local.md"))
PLAIN = {ROOT / name for name in ("README.md", "CLAUDE.md", "CONTRIBUTING.md", "NOTICE.md")}      # no line on top
HOME = ROOT / "README.md"


def prose(page: Path) -> str:
    return re.sub(r"```.*?```", "", page.read_text(), flags=re.S)


def anchors(page: Path) -> set[str]:
    """The anchors GitHub gives a page's headings."""
    found: set[str] = set()
    for heading in re.findall(r"^#+ (.+)$", prose(page), re.M):
        text = re.sub(r"\[([^]]*)]\([^)]*\)", r"\1", heading).strip().lower()
        slug = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
        n = 0
        while (name := f"{slug}-{n}" if n else slug) in found:
            n += 1
        found.add(name)
    return found


def links(page: Path) -> list[tuple[str, Path, str]]:
    """(as written, the file, the anchor) of every link and picture that stays in the repository."""
    written = re.findall(r"]\(([^)\s]+)\)", prose(page))
    inside = [w for w in written if not re.match(r"[a-z]+:", w)]
    return [(w, (page.parent / w.partition("#")[0]).resolve() if w[0] != "#" else page, w.partition("#")[2]) for w in inside]


def broken(page: Path) -> list[str]:
    return [w for w, file, anchor in links(page)
            if not file.exists() or (anchor and (file.suffix != ".md" or anchor not in anchors(file)))]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_work(page):
    assert broken(page) == []


@pytest.mark.parametrize("page", [p for p in PAGES if p not in PLAIN], ids=lambda p: str(p.relative_to(ROOT)))
def test_says_where_it_is(page):
    title, _, path = page.read_text().splitlines()[:3]
    assert title.startswith("# ")
    assert path.startswith("[Home](") and links(page)[0][1] == HOME


def test_every_page_can_be_reached_from_the_readme():
    seen, todo = {HOME}, [HOME]
    while todo:
        for _, file, _ in links(todo.pop()):
            if file.is_dir():
                file = file / "README.md"
            if file.suffix == ".md" and file.is_file() and file not in seen:
                seen.add(file)
                todo.append(file)
    assert [str(p.relative_to(ROOT)) for p in PAGES if p not in seen | PLAIN] == []


def test_a_broken_link_is_found(tmp_path):
    (tmp_path / "other.md").write_text("# Other\n\n## A part, & more\n")
    page = tmp_path / "page.md"
    page.write_text("# Page\n\n[a](other.md) [b](other.md#a-part--more) [c](#page) [d](https://example.com)\n"
                    "[e](missing.md) [f](other.md#gone) ![g](no.png)\n\n```\n[h](in-code.md)\n```\n")
    assert broken(page) == ["missing.md", "other.md#gone", "no.png"]

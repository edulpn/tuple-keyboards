# Tuple keyboards: notes for Claude Code

- Split keyboards generated from Python. The design starts at `docs/design.md`; read it and the page of what you are changing first.
- Setup: Python 3.12 or later, `pip install -r requirements.txt`. Checks: `python3 -m pytest`. A keyboard's builds: `python3 -m tuple_kb resolve tuple58`. Adding a plugin: `docs/plugins.md`.
- Git: never add trailers or AI attribution of any kind (Co-Authored-By, "Generated with" footers, session links) to commits, PRs, issues or anything on the repo. Work on a branch; the maintainer merges PRs.
- The repo is public: no personal notes, handover files or business plans in it.
- Half boards are reversible: one board serves both halves. This is a fixed requirement.
- Every design change is checked by the suites (fit, DRC, copper and circuit simulations) rather than by eye. A new kind of part or constraint brings its own check.
- Docs: one topic per page, listed in `README.md`, with the "Home › Docs" line on top. A keyboard's own figures go on its page. Link an outside fact to its source. A change updates its pages in the same pull request.
- Docs voice: plain, concrete; "rev 1 / rev 2", never v1 / v2; the halves are `lhs` and `rhs`.

# Tuple keyboards: notes for Claude Code

- Split keyboards generated from Python. The design is in `docs/design/`; read the platform spec before changing anything.
- Git: never add trailers or AI attribution of any kind (Co-Authored-By, "Generated with" footers, session links) to commits, PRs, issues or anything on the repo. Work on a branch; the maintainer merges PRs.
- The repo is public: no personal notes, handover files or business plans in it.
- Half boards are reversible: one board serves both halves. This is a fixed requirement.
- Every design change is checked by the suites (fit, DRC, copper and circuit simulations) rather than by eye. A new kind of part or constraint brings its own check.
- Docs voice: plain, concrete; "rev 1 / rev 2", never v1 / v2; the halves are `lhs` and `rhs`.

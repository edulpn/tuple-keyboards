# Tuple keyboards

`let keyboard: (lhs: Half, rhs: Half)`

Split keyboards generated entirely from Python, wired or wireless from the same board, with modules (trackpads, knobs, pointing sticks, screens) as plugins. By [edulpn](https://github.com/edulpn).

**Status: design stage.** Nothing here can be built yet. The design is being written down first, in [`docs/design/`](docs/design/2026-12-22-platform.md).

Tuple follows [Compose](https://github.com/edulpn/compose-keyboards), a platform for one-piece split keyboards, and keeps its rule: everything comes from code, and every output is checked by simulations and fit checks rather than by eye.

## Licensing

Free to build for yourself: print the parts, order your own boards, fork it, remix it. Selling kits, boards or printed parts made from it needs my permission.

- **The keyboard designs are [CC BY-NC-SA 4.0](LICENSE-CC-BY-NC-SA-4.0):** the generator code with its parameters and layouts, everything it produces, and the docs and images.
- **Generic helpers that contain no keyboard design are [MIT](LICENSE).** Each one says so in its own folder.
- **Third-party material** keeps its own licence, listed in [NOTICE.md](NOTICE.md).
- **Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md).

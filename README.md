# Tuple keyboards

`let keyboard: (lhs: Half, rhs: Half)`

Split keyboards generated entirely from Python, wired or wireless from the same board, with modules (trackpads, knobs, pointing sticks, screens) as plugins. By [edulpn](https://github.com/edulpn).

**Status: the first boards are designed:** the half board, a knob and a trackpad adapter. Their copper is laid and passes the [checks](docs/checks.md), but nothing has been ordered or built. The [case](docs/case.md) is designed and passes its checks too, and the [firmware](docs/firmware.md) is generated and compiles.

## Keyboards

- **[Tuple58](keyboards/tuple58/README.md):** the Lily58 layout (58 keys), by kata0510, with a knob and a trackpad.

## Docs

- **[Platform design](docs/design.md):** what Tuple has to do, and its pages:
  - **[Controllers](docs/controllers.md):** which boards fit, and what every pin does.
  - **[Half board](docs/half-board.md):** one reversible board, the key matrix, RGB, the solder jumpers.
  - **[Power and link](docs/power-and-link.md):** 5 V, the cable or Bluetooth between the halves, the battery.
  - **[Modules](docs/modules.md):** the connector, the bays, the knob and the trackpad.
  - **[Case](docs/case.md):** the four printed parts, the tent, the openings, printing, screws.
  - **[Firmware](docs/firmware.md):** QMK and ZMK, the keymap, putting it on.
  - **[Ordering](docs/ordering.md)** and the **[build guide](docs/building.md):** from an empty desk to a keyboard.
  - **[Code](docs/code.md):** layers, the design model, plugins, the resolver.
  - **[Checks](docs/checks.md):** what has to pass.
- **[Plugins](docs/plugins.md):** the ones there are, and how to write one.
- **[Roadmap](docs/roadmap.md):** the risks to settle first, and the phases.

Tuple follows [Compose](https://github.com/edulpn/compose-keyboards), a platform for one-piece split keyboards, and keeps its rule: everything comes from code, and every output is checked by simulations and fit checks rather than by eye.

## Licensing

Free to build for yourself: print the parts, order your own boards, fork it, remix it. Selling kits, boards or printed parts made from it needs my permission.

- **The keyboard designs are [CC BY-NC-SA 4.0](LICENSE-CC-BY-NC-SA-4.0):** the generator code with its parameters and layouts, everything it produces, and the docs and images.
- **Generic helpers that contain no keyboard design are [MIT](LICENSE).** Each one says so in its own folder.
- **Third-party material** keeps its own licence, listed in [NOTICE.md](NOTICE.md).
- **Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md).

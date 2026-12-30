# Tuple keyboards

`let keyboard: (lhs: Half, rhs: Half)`

Split keyboards generated entirely from Python, wired or wireless from the same board, with modules (trackballs, trackpads, knobs, sliders, switches, screens, keys) as plugins. By [edulpn](https://github.com/edulpn).

**Status: the first keyboard is designed, and nobody has built one yet.** Its boards, [case](docs/case.md) and [firmware](docs/firmware.md) pass the [checks](docs/checks.md), and there is a [build guide](docs/building.md). What only a real one can show is in the [roadmap](docs/roadmap.md).

## Keyboards

- **[Tuple58](keyboards/tuple58/README.md):** the Lily58 layout (58 keys), by kata0510, with a bay on each half for any of ten modules: a trackball, a trackpad, a knob, a knob with a screen, a larger screen, a scroll dial, sliders, toggle switches, four more keys, or a touchscreen with its own controller.

## Docs

- **[Platform design](docs/design.md):** what Tuple has to do, and its pages:
  - **[Controllers](docs/controllers.md):** which boards fit, and what every pin does.
  - **[Half board](docs/half-board.md):** one reversible board, the key matrix, RGB, the solder jumpers.
  - **[Power and link](docs/power-and-link.md):** 5 V, the cable or Bluetooth between the halves, the battery.
  - **[Modules](docs/modules.md):** the bays, and the modules that go in them.
  - **[Pointing modules](docs/pointing.md):** what the ball and the pad do, and the keys that tune them.
  - **[Module port](docs/port.md):** the 22 contacts between a half and its module, and what they are good for.
  - **[A module with its own controller](docs/own-controller.md):** how to make one of your own, without touching the keyboard's firmware.
  - **[Case](docs/case.md):** the four printed parts, the tent, the openings, printing, screws.
  - **[Firmware](docs/firmware.md):** QMK and ZMK, the keymap, putting it on.
  - **[Ordering](docs/ordering.md)** and the **[build guide](docs/building.md):** from an empty desk to a keyboard.
  - **[Daily use](docs/daily-use.md):** pointers, Bluetooth, the battery, changing a module.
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

# Code

[Home](../README.md) › Docs › [Platform design](design.md) › Code

How the generator is organised: layers that import in one direction, a keyboard as plain data, everything optional as a plugin, and a resolver that refuses a combination that can't work.

## Layers

```
tuple_kb/
  core/        units, geometry, parts, the design model, the plugin interface, the resolver
  backends/    kicad, cad, spice: one folder per outside tool
  build/       half board, module boards, case, firmware, parts list, order files
  verify/      the checks, each a function of a design and its outputs
  render/      pictures for the docs
plugins/       controllers/ matrices/ switches/ lighting/ links/ power/ modules/
keyboards/     tuple58/: keys, bays, builds, hand-laid copper, docs
docs/          the platform's pages
```

Allowed imports, enforced by a test:

- `core` imports nothing from the project.
- `backends` imports `core`.
- `build` imports `core` and `backends`.
- `verify` and `render` import `core`, `backends` and `build`.
- `plugins` import `core` and files in their own folder, and shapely for shapes.
- `keyboards` import `core` and files in their own folder, and name their plugins by id.
- A check in `verify` takes a design and yields `Check`s: what was looked at, whether it passed, and the figure next to its limit.
- Only `backends/kicad` may import KiCad's Python module, and the same holds for every other outside tool. `core` uses numpy and shapely; it describes solids as plain shapes (extrusions, cylinders, cuts) that `backends/cad` turns into CAD, so a plugin needs no CAD code of its own.

## The design model

A keyboard is data. Its `__init__.py` calls it `KEYBOARD`, which is how the tool finds it:

```python
KEYBOARD = Keyboard(
    id="tuple58",
    title="Tuple58",
    switch="mx-hotswap",
    matrix="direct-5x6",
    keys=KEYS,                       # position, angle, size, matrix position
    controller=CONTROLLER,           # where it sits
    bays={"inner": Bay(BAY, opening=OPENING)},    # where, and how the board is open under it
    places=PLACES,                   # where the parts go that belong to no key
    outline=OUTLINE,                 # the board's, besides the keys
    led_order=LED_ORDER,             # which LED passes its data to which
    exits=EXITS,                     # how rows and columns reach the controller's pins
    apart=APART,                     # keys outside the grid of rows and columns
    wires=WIRES,                     # the copper laid by hand for this keyboard, beside the keys' own
    screws=SCREWS,
    texts=TEXTS,                     # what is printed on the board
    case=CASE,                       # its tent, the lid's screws, the pillars, the battery's place
    layers=LAYERS,                   # the keymap
    builds={
        "wired": Build(controller="rp2040-ce", link="usb-c", modules=KNOB_AND_TRACKPAD),
        "wired-rgb": Build(controller="rp2040-ce", link="usb-c", lighting="sk6812-mini-e", modules=KNOB_AND_TRACKPAD),
        "wireless": Build(controller="nice-nano", link="ble", power="lipo-500", modules=KNOB_AND_TRACKPAD),
        ...                          # and the same three with the trackball
    },
)
```

A build's `modules` say what goes in each half's bays: `{"lhs": {"inner": "knob-ec11"}, "rhs": {"inner": "trackpad-tps43"}}`.

`resolve(keyboard, build, plugins)` returns a frozen `Design`: its controller, matrix and modules, every signal on a pin, every rail with its budget, the parts on each half, and the [solder jumpers](half-board.md#solder-jumpers) to close on each half. All later steps take that value and nothing else. Settings come in as arguments, never from environment variables read inside the code.

The half board is planned from **all** the builds together, so [one board for every build](design.md#requirements) holds by construction.

## The plugin interface

```python
@dataclass(frozen=True)
class Plugin:
    id: str
    kind: Kind                       # controller, matrix, switch, lighting, link, power, module
    title: str
    needs: Needs                     # signals and which are fast, rails and current, bus addresses, features
    provides: Provides               # pins, rails and limits, features, matrix size, key pitch
    parts: Mapping[str, Part]        # what it puts on the half board: the place, and the part there
    outline: tuple[Point, ...]       # a module's shape, to fit its bay
    carrier: Carrier | None          # a module's own board: outline, parts, wires
    body: Body | None                # what a module adds to its lid and cuts out of it, and the room it takes
    firmware: Mapping[str, Fragment] # "qmk" and/or "zmk": what it adds there
    encoder: Encoder | None          # a module's knob
    pointer: Pointer | None          # its sensor
    keys: tuple[Contact, ...]        # its keys
    screen: Screen | None
    sliders: int                     # how many it has
    chip_keys: int                   # keys that its own controller tells of
    checks: tuple[Check, ...]        # its own, run with the platform's
```

Its page is the `README.md` in its folder.

A field is added in the phase that first uses it. So far a plugin has no `checks`.

- **A part** (`core/parts`) holds a component's body, footprint, pins, electrical limits, ratings and ordering names. Boards, case, [checks](checks.md), simulations and parts lists read the same object.
- **Built-in features use the same interface** as modules. The controller, switch and lighting plugins are what prove it is enough.
- **A template plugin and a test kit** come with the core: a new plugin gets a standard set of checks by being in the folder. [Plugins](plugins.md) lists them all and says how to write one.

## The modules' firmware

One set of C files in [`build/firmware/modules`](../tuple_kb/build/firmware/modules) runs every [module](modules.md), under both firmwares:

- **`core`** knows neither QMK nor ZMK, only the lines of the [port](port.md), through the few functions in `port.h`. `bay.c` finds out [which module there is](modules.md#how-a-half-knows-its-module) and starts what it has: `pointer.c` with a driver per sensor, `knob.c`, `contacts.c` for keys and switches, `sliders.c`, `screen.c`, `own.c` for a module with a [controller of its own](own-controller.md).
- **`qmk`** and **`zmk`** give it those lines, and pass on what comes out: a press at a place of the keymap, clicks of the knob, movement.
- **`modules.c`** is the list of all modules. The generator writes it from their [plugins](plugins.md).

As `core` needs no controller, a [test](checks.md#the-firmware) runs it on a computer.

## The resolver

It stops the build, naming the plugins involved, when:

- two plugins need the same pin, or a signal lands on a pin that can't carry it;
- two plugins have a part in the same place, such as two modules on one connector;
- two devices share an I2C address or a chip select;
- a rail is missing, or the current is over the rail's limit or USB's;
- too little voltage would be left for the [far half's last LED](half-board.md#brightness);
- something a plugin relies on isn't there, such as a battery for Bluetooth;
- a module asks for something the [port](port.md) doesn't carry;
- a module doesn't fit its bay, or keys, bays and controller overlap;
- a matrix position is used twice or lies outside the matrix, or a key is on the one kept for a module's push button;
- a plugin doesn't support the build's firmware;
- the builds of one keyboard would need different boards.

## Outside tools

- **KiCad 10**, through its `pcbnew` Python module, inside `backends/kicad` only. That module is due to be replaced by a new interface in a later KiCad, so the rest of the code sees our own board model.
- **No autorouter.** All copper is [laid by hand, as code](half-board.md#copper).
- **CadQuery** for solids, **ngspice** for circuits.
- **QMK and ZMK** pinned to exact commits.
- One container image holds all of it, for CI and local use.

## Commands

`python3 -m tuple_kb <step> <keyboard> [--build <name> [--lhs <module>] [--rhs <module>]]`, in the [container](../CONTRIBUTING.md):

| step | what it does |
|---|---|
| `resolve` | works out the builds and shows what goes where |
| `check` | runs the [checks](checks.md): circuit, boards, firmware and case |
| `order` | writes the KiCad files of the half board and its modules' boards, and for each the archive of Gerber and drill files to order it with |
| `print` | writes the [case's parts](case.md#printing) as STL and STEP, each lying as it is printed |
| `firmware` | writes each build's [QMK or ZMK sources](firmware.md) |
| `parts` | writes the [parts page](ordering.md) and a table for a shop's cart |
| `render` | draws those boards from both sides, the case, and the keymap |

Outputs go to `out/<keyboard>/<build>/`; what the builds share, the boards and the case, goes to `out/<keyboard>/shared/`.

**Any module on any half:** `--lhs` and `--rhs` put another [module](modules.md) in a build, for every step. This checks four keys beside a trackball, and `order`, `print` and `parts` write what it takes. The [firmware](firmware.md) is the same whichever modules a build has:

```sh
python3 -m tuple_kb check tuple58 --build wired --lhs keys-choc4 --rhs trackball-34
```

Its files go to a folder with the modules in its name. Without `--build`, `order` and `print` write the board of every module there is, and its lid for either half.

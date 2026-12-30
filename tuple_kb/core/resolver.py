"""Turns a keyboard and one of its builds into a Design, or says everything that is wrong with it."""
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from types import MappingProxyType

from tuple_kb.core import geometry
from tuple_kb.core import values as v
from tuple_kb.core.firmware import BUTTON
from tuple_kb.core.keyboard import SIDES, Build, Keyboard
from tuple_kb.core.parts import Part
from tuple_kb.core.plugin import Kind, Plugin
from tuple_kb.core.schematic import MODULE_KEY, MODULE_PORT, RAW, V5
from tuple_kb.core.signals import JUMPERED, SHARED, SOCKET, Jumper, Signal, bus_instances, can_carry, hole_for

KEY_LINES = (Signal.GPIO1, Signal.GPIO2, Signal.SCLK, Signal.MOSI)      # MISO and CS say which module it is: core/straps.py
OVERLAP_MM2 = 0.01      # less than this is rounding, not an overlap


class Rule(StrEnum):
    UNKNOWN = "unknown"                 # a plugin, side or bay that doesn't exist, or of the wrong kind
    PIN_CLASH = "pin-clash"             # two plugins on one signal (a chip select is a signal), or two signals on one pin
    PIN_FUNCTION = "pin-function"       # a signal on a pin that can't carry it
    PART_CLASH = "part-clash"           # two plugins with a part in one place, such as the module connector
    ADDRESS_CLASH = "address-clash"     # two devices on one I2C address
    FEATURE_MISSING = "feature-missing"
    RAIL_MISSING = "rail-missing"
    RAIL_OVER = "rail-over"
    USB_OVER = "usb-over"
    LED_VOLTS = "led-volts"             # too little for the LEDs of the half that is further from the computer
    PORT = "port"                       # a module that asks for what its connector doesn't carry
    BAY_FIT = "bay-fit"                 # a module larger than its bay
    PLACE_CLASH = "place-clash"         # keys, bays and controller on top of each other
    MATRIX = "matrix"                   # a position used twice or outside the matrix, or a button with none
    FIRMWARE = "firmware"
    BOARD = "board"                     # the builds would need different boards


@dataclass(frozen=True)
class Problem:
    rule: Rule
    text: str


class ResolveError(Exception):
    def __init__(self, what: str, problems: tuple[Problem, ...]):
        self.problems = problems
        super().__init__(what + ":\n" + "\n".join(f"  [{p.rule}] {p.text}" for p in problems))


@dataclass(frozen=True)
class PinUse:
    hole: str                           # "D4"
    chip: str                           # "GP4"
    users: tuple[str, ...]              # plugin ids


@dataclass(frozen=True)
class RailUse:
    """What a half's own plugins draw. On a cable, the 5 V line also carries what the other half takes."""
    used_ma: float
    limit_ma: float


@dataclass(frozen=True)
class Half:
    plugins: tuple[Plugin, ...]
    pins: Mapping[Signal, PinUse]
    rails: Mapping[str, RailUse]
    parts: Mapping[str, Part]           # place on the half board: the part fitted there
    modules: Mapping[str, Plugin]       # bay: the module in it
    jumpers: Mapping[Jumper, bool]      # whether it is closed on this half


@dataclass(frozen=True)
class Design:
    """One build, worked out. Everything downstream reads this and nothing changes it."""
    keyboard: Keyboard
    build: str
    controller: Plugin
    firmware: str
    pitch: tuple[float, float]          # mm between keys, across and along
    matrix: tuple[int, int]             # rows, columns
    halves: Mapping[str, Half]
    usb: RailUse                        # what one USB port sees
    board: Mapping[str, str]            # place: footprint, the same for every build of the keyboard
    modules: tuple[Plugin, ...]         # every one there is, by id, whichever are in this build's bays: its firmware knows them all


def resolve(keyboard: Keyboard, build: str, plugins: Mapping[str, Plugin]) -> Design:
    """The design of one build. Raises ResolveError with every problem found."""
    if build not in keyboard.builds:
        raise ResolveError(keyboard.id, (Problem(Rule.UNKNOWN, f"no build '{build}'; it has {_names(keyboard.builds)}"),))
    what = f"{keyboard.id}, build {build}"
    unknown = tuple(_unknown(keyboard, plugins))
    if unknown:                         # nothing else can be worked out without them
        raise ResolveError(what, unknown)

    fitted = {name: {side: _fitted(keyboard, b, side, plugins) for side in SIDES} for name, b in keyboard.builds.items()}
    sides = fitted[build]
    controller = plugins[keyboard.builds[build].controller]
    pitch = plugins[keyboard.switch].provides.pitch
    matrix = plugins[keyboard.matrix].provides.matrix

    problems: list[Problem] = []
    halves = {}
    for side, on_side in sides.items():
        pins = _pins(on_side, controller)
        rails = _rails(on_side, controller, len(keyboard.keys))
        parts = {place: part for p in on_side for place, part in p.parts.items()}
        modules = {bay: plugins[name] for bay, name in keyboard.builds[build].modules.get(side, {}).items()}
        jumpers = _jumpers(side, on_side, controller, pins)
        halves[side] = Half(on_side, *map(MappingProxyType, (pins, rails, parts, modules, jumpers)))
        found = (*_pin_problems(on_side, controller), *_part_problems(on_side), *_address_problems(on_side),
                 *_feature_problems(on_side),
                 *_rail_problems(on_side, controller, rails), *_port_problems(modules), *_key_problems(modules),
                 *_bay_problems(keyboard, modules))
        problems += [Problem(p.rule, f"{side}: {p.text}") for p in found]
    usb = _usb(halves, controller, plugins[keyboard.builds[build].link])
    if usb.used_ma > usb.limit_ma:
        problems.append(Problem(Rule.USB_OVER, f"it draws {usb.used_ma:.0f} mA, USB gives {usb.limit_ma:.0f} mA"))
    elif any(p.kind is Kind.LIGHTING for p in sides["lhs"]) and (volts := far_volts(halves, usb)) < v.LED_LOWEST_VOLTS:
        problems.append(Problem(Rule.LED_VOLTS, f"the far half's last LED gets {volts:.2f} V and needs {v.LED_LOWEST_VOLTS:.2f} V: "
                                                f"too much for the cables at {usb.used_ma:.0f} mA"))
    problems += _place_problems(keyboard, pitch)
    problems += _matrix_problems(keyboard, matrix)
    problems += _firmware_problems(sides, controller)
    board, clashes = _board(fitted)
    problems += clashes
    if problems:
        raise ResolveError(what, tuple(problems))
    return Design(keyboard, build, controller, _firmware(controller), pitch, matrix, MappingProxyType(halves), usb,
                  MappingProxyType(board), tuple(sorted((p for p in plugins.values() if p.kind is Kind.MODULE), key=lambda p: p.id)))


# ---------------------------------------------------------------- which plugins
def _slots(keyboard: Keyboard, build: Build) -> Iterator[tuple[Kind, str]]:
    yield Kind.CONTROLLER, build.controller
    yield Kind.MATRIX, keyboard.matrix
    yield Kind.SWITCH, keyboard.switch
    yield Kind.LINK, build.link
    if build.lighting:
        yield Kind.LIGHTING, build.lighting
    if build.power:
        yield Kind.POWER, build.power


def _modules(keyboard: Keyboard) -> Iterable[tuple[str, str, str]]:
    """Side, bay and plugin of every build's modules, each once."""
    return dict.fromkeys((side, bay, module) for b in keyboard.builds.values() for side, bays in b.modules.items()
                         for bay, module in bays.items())


def _unknown(keyboard: Keyboard, plugins: Mapping[str, Plugin]) -> Iterator[Problem]:
    wanted = [slot for b in keyboard.builds.values() for slot in _slots(keyboard, b)]
    for side in dict.fromkeys(side for b in keyboard.builds.values() for side in b.modules):
        if side not in SIDES:
            yield Problem(Rule.UNKNOWN, f"modules on '{side}'; the sides are {_names(SIDES)}")
    for side, bay, module in _modules(keyboard):
        wanted.append((Kind.MODULE, module))
        if bay not in keyboard.bays:
            yield Problem(Rule.UNKNOWN, f"{side}: {module} is in bay '{bay}'; the bays are {_names(keyboard.bays)}")
    for kind, name in dict.fromkeys(wanted):
        if name not in plugins:
            yield Problem(Rule.UNKNOWN, f"there is no {kind} plugin '{name}'")
        elif plugins[name].kind != kind:
            yield Problem(Rule.UNKNOWN, f"{name} is a {plugins[name].kind} plugin, used as a {kind}")


def _fitted(keyboard: Keyboard, build: Build, side: str, plugins: Mapping[str, Plugin]) -> tuple[Plugin, ...]:
    names = [name for _, name in _slots(keyboard, build)] + list(build.modules.get(side, {}).values())
    dimmed = any(plugins[name].dims_leds for bays in build.modules.values() for name in bays.values())
    return tuple(replace(p, needs=replace(p.needs, key_current_ma=p.needs.dimmed.key_current_ma)) if dimmed and p.needs.dimmed else p
                 for p in map(plugins.get, names))


# ---------------------------------------------------------------- one half
def _users(plugins: tuple[Plugin, ...]) -> dict[Signal, tuple[str, ...]]:
    users = defaultdict(list)
    for p in plugins:
        for signal in p.needs.signals:
            users[signal].append(p.id)
    return {signal: tuple(users[signal]) for signal in Signal if signal in users}


def _pins(plugins: tuple[Plugin, ...], controller: Plugin) -> dict[Signal, PinUse]:
    out = {}
    for signal, users in _users(plugins).items():
        hole = hole_for(signal, controller.provides.pins)
        if hole:                        # a missing pin is reported by _pin_problems
            out[signal] = PinUse(hole, controller.provides.pins[hole].name, users)
    return out


def _jumpers(side: str, plugins: tuple[Plugin, ...], controller: Plugin,
             pins: Mapping[Signal, PinUse]) -> dict[Jumper, bool]:
    led_kinds = {p.kind for p in plugins if Signal.LED_DATA in p.needs.signals}
    led_hole = pins[Signal.LED_DATA].hole if Signal.LED_DATA in pins else None
    return {Jumper.FIVE_VOLTS: "5V" in controller.provides.rails_ma,
            Jumper.COL5: Signal.COL5 in pins and pins[Signal.COL5].hole == JUMPERED[Signal.COL5],
            Jumper.RHS: side == "rhs" and Signal.HAND in pins,
            Jumper.LED_BYPASS: led_hole in SOCKET[Signal.LED_DATA][0] and Kind.LIGHTING not in led_kinds,
            Jumper.LED_LINK: led_hole == JUMPERED[Signal.LED_DATA]}


def _pin_problems(plugins: tuple[Plugin, ...], controller: Plugin) -> Iterator[Problem]:
    pins, on_hole, buses = controller.provides.pins, defaultdict(list), defaultdict(dict)
    for signal, users in _users(plugins).items():
        holes, function = SOCKET[signal]
        # the matrix leaves one of its positions to a module's push button
        rivals = [p.id for p in plugins if signal in p.needs.signals and not (signal in BUTTON and p.kind is Kind.MATRIX)]
        if len(rivals) > 1 and signal not in SHARED:
            yield Problem(Rule.PIN_CLASH, f"{' and '.join(rivals)} both use {signal}")
        hole = hole_for(signal, pins)
        if hole is None:
            yield Problem(Rule.PIN_FUNCTION, f"{', '.join(users)}: {signal} is on {' and '.join(holes)}, "
                                             f"where {controller.id} has no pin")
            continue
        on_hole[hole].append(signal)
        if not can_carry(pins[hole].functions, function):
            yield Problem(Rule.PIN_FUNCTION, f"{', '.join(users)}: {signal} needs '{function}' on {hole}, "
                                             f"which {controller.id} doesn't have there")
        elif signal is Signal.LED_DATA and hole not in holes and any(p.kind == Kind.LIGHTING for p in plugins):
            yield Problem(Rule.PIN_FUNCTION, f"the keys' LEDs take their data from {' or '.join(holes)}, and {controller.id} "
                                             "needs that for another signal")
        elif "." in function:
            buses[function.split(".")[0]][signal] = bus_instances(pins[hole].functions, function)
        for p in plugins:
            if signal in p.needs.fast and not can_carry(pins[hole].functions, "fast"):
                yield Problem(Rule.PIN_FUNCTION, f"{p.id} changes {signal} faster than {controller.id}'s {pins[hole].name} may")
    for hole, signals in on_hole.items():
        if len(signals) > 1:
            yield Problem(Rule.PIN_CLASH, f"{' and '.join(signals)} are both on {hole} of {controller.id}")
    for bus, instances in buses.items():
        if not frozenset.intersection(*instances.values()):
            yield Problem(Rule.PIN_FUNCTION, f"{controller.id}: {', '.join(instances)} are not on one {bus} bus")


def _part_problems(plugins: tuple[Plugin, ...]) -> Iterator[Problem]:
    users = defaultdict(list)
    for p in plugins:
        for place in p.parts:
            users[place].append(p.id)
    for place, names in users.items():
        if len(names) > 1:
            yield Problem(Rule.PART_CLASH, f"{' and '.join(names)} both need the {place}")


def _address_problems(plugins: tuple[Plugin, ...]) -> Iterator[Problem]:
    devices = defaultdict(list)
    for p in plugins:
        for address in p.needs.i2c:
            devices[address].append(p.id)
    for address, names in devices.items():
        if len(names) > 1:
            yield Problem(Rule.ADDRESS_CLASH, f"{' and '.join(names)} both answer at I2C address 0x{address:02x}")


def _feature_problems(plugins: tuple[Plugin, ...]) -> Iterator[Problem]:
    there = frozenset().union(*(p.provides.features for p in plugins))
    for p in plugins:
        for feature in sorted(p.needs.features - there):
            yield Problem(Rule.FEATURE_MISSING, f"{p.id} needs '{feature}', which nothing in this build provides")


def _draw(plugin: Plugin, keys: int, rails: Mapping[str, float]) -> dict[str, float]:
    """What the controller's RAW pin gives is 5 V on a wired build, and counts as that."""
    draw = defaultdict(float)
    for needs, times in ((plugin.needs.current_ma, 1), (plugin.needs.key_current_ma, keys)):
        for rail, ma in needs.items():
            draw[V5 if rail == RAW and V5 in rails else rail] += ma * times
    return dict(draw)


def _port_problems(modules: Mapping[str, Plugin]) -> Iterator[Problem]:
    for module in modules.values():
        asked = {*module.needs.current_ma, *module.needs.key_current_ma, *map(str, module.needs.signals)}
        for net in sorted(asked - {*map(str, MODULE_PORT.values())}):
            yield Problem(Rule.PORT, f"{module.id} needs {net}, which the module port doesn't carry")
        keys = {signal for signal in module.needs.signals if signal.startswith(("row", "col"))}
        if keys and keys != {*BUTTON}:
            yield Problem(Rule.PORT, f"{module.id} needs {_names(sorted(keys))}; of the matrix it can only have {_names(BUTTON)}, "
                                     "for a push button")
        if Signal.LED_DATA in module.needs.signals and RAW not in module.needs.current_ma:
            yield Problem(Rule.PORT, f"{module.id} has lights that don't run from RAW, and behind the keys' LEDs their data is at 5 V")


def _key_problems(modules: Mapping[str, Plugin]) -> Iterator[Problem]:
    """Each key of a module closes a line of its own to ground. The rows and columns are the half's."""
    for module in modules.values():
        lines = [key.line for key in module.keys]
        for line in sorted({*lines} - {*KEY_LINES}):
            yield Problem(Rule.PORT, f"{module.id} has a key on {line}; it can be on {_names(map(str, KEY_LINES))}")
        for line in sorted({*lines} & {*KEY_LINES} - {*module.needs.signals}):
            yield Problem(Rule.PORT, f"{module.id} has a key on {line}, which isn't among the signals it needs")
        for line in sorted({line for line in lines if lines.count(line) > 1}):
            yield Problem(Rule.PORT, f"{module.id} has {lines.count(line)} keys on {line}")


def _rails(plugins: tuple[Plugin, ...], controller: Plugin, keys: int) -> dict[str, RailUse]:
    return {rail: RailUse(sum(_draw(p, keys, controller.provides.rails_ma).get(rail, 0.0) for p in plugins), limit)
            for rail, limit in controller.provides.rails_ma.items()}


def _rail_problems(plugins: tuple[Plugin, ...], controller: Plugin, rails: Mapping[str, RailUse]) -> Iterator[Problem]:
    for p in plugins:
        for rail in sorted(_draw(p, 1, rails).keys() - rails.keys()):
            yield Problem(Rule.RAIL_MISSING, f"{p.id} needs {rail}, which {controller.id} doesn't provide")
    for rail, use in rails.items():
        if use.used_ma > use.limit_ma:
            yield Problem(Rule.RAIL_OVER, f"{rail} carries {use.used_ma:.0f} mA, the limit is {use.limit_ma:.0f} mA")


def _bay_problems(keyboard: Keyboard, modules: Mapping[str, Plugin]) -> Iterator[Problem]:
    for name, module in modules.items():
        box = keyboard.bays[name].box
        shapes = [module.outline]
        if module.carrier:                          # on the rhs it is turned by half a turn
            x0, y0, x1, y1 = module.carrier.outline
            shapes += [((s * x0, s * y0), (s * x1, s * y0), (s * x1, s * y1), (s * x0, s * y1)) for s in (1, -1)]
        if not all(geometry.box_shape(box).covers(geometry.outline_in_box(shape, box)) for shape in shapes):
            yield Problem(Rule.BAY_FIT, f"{module.id} is larger than bay '{name}' ({box.x1 - box.x0:g} x {box.y1 - box.y0:g} mm)")


# ---------------------------------------------------------------- the whole keyboard
def _usb(halves: Mapping[str, Half], controller: Plugin, link: Plugin) -> RailUse:
    """Both halves hang on one port when the link carries 5 V; otherwise each goes on USB by itself, to charge."""
    each = [sum(rail.used_ma for rail in half.rails.values()) for half in halves.values()]
    used = sum(each) if "5V" in link.needs.current_ma else max(each) + controller.provides.charge_ma
    return RailUse(used, controller.provides.usb_ma)


def far_volts(halves: Mapping[str, Half], usb: RailUse) -> float:
    """5 V as it gets to the far half's last LED, with everything on and each value at its worst. Either half can be the far one."""
    raw = v.USB_VOLTS[0] - v.CONTROLLER_DIODE_VOLTS[1] - usb.used_ma / 1000 * (v.USB_CABLE_OHMS[1] + v.CONTROLLER_FUSE_OHMS[1])
    far = max(sum(rail.used_ma for rail in half.rails.values()) for half in halves.values()) / 1000
    return raw - far * (2 * v.FUSE_OHMS[1] + v.LINK_CABLE_OHMS[1] + sum(v.BOARD_OHMS))


def _place_problems(keyboard: Keyboard, pitch: tuple[float, float]) -> Iterator[Problem]:
    places = [(f"key at row {k.row}, column {k.col}", geometry.key_shape(k, pitch)) for k in keyboard.keys]
    places += [(f"bay '{name}'", geometry.box_shape(bay.box)) for name, bay in keyboard.bays.items()]
    places.append(("the controller", geometry.box_shape(keyboard.controller)))
    for i, (name, shape) in enumerate(places):
        for other, other_shape in places[i + 1:]:
            area = shape.intersection(other_shape).area
            if area > OVERLAP_MM2:
                yield Problem(Rule.PLACE_CLASH, f"{name} and {other} overlap by {area:.1f} mm²")


def _matrix_problems(keyboard: Keyboard, matrix: tuple[int, int]) -> Iterator[Problem]:
    rows, cols = matrix
    users = defaultdict(list)
    for k in keyboard.keys:
        users[k.row, k.col].append(f"the key at {k.x:g}, {k.y:g}")
    if keyboard.bays:
        users[MODULE_KEY].append("a module's key")
    for (row, col), names in users.items():
        if not (0 <= row < rows and 0 <= col < cols):
            yield Problem(Rule.MATRIX, f"{names[0]} is at row {row}, column {col}, outside the {rows} x {cols} matrix")
        if len(names) > 1:
            yield Problem(Rule.MATRIX, f"{' and '.join(names)} share row {row}, column {col}")


def _firmware(controller: Plugin) -> str:
    (firmware,) = controller.firmware   # a controller plugin names exactly one: tests/test_plugins.py
    return firmware


def _firmware_problems(sides: Mapping[str, tuple[Plugin, ...]], controller: Plugin) -> Iterator[Problem]:
    firmware = _firmware(controller)
    for p in dict.fromkeys(p.id for on_side in sides.values() for p in on_side if firmware not in p.firmware):
        yield Problem(Rule.FIRMWARE, f"{p} doesn't work with {firmware}, the firmware of {controller.id}")


def _board(fitted: Mapping[str, Mapping[str, tuple[Plugin, ...]]]) -> tuple[dict[str, str], list[Problem]]:
    """The places on the half board that all builds and both sides need together."""
    wanted = defaultdict(lambda: defaultdict(list))     # place: footprint: "build/side"
    for build, sides in fitted.items():
        for side, plugins in sides.items():
            for p in plugins:
                for place, part in p.parts.items():
                    wanted[place][part.footprint].append(f"{build}/{side}")
    problems = [Problem(Rule.BOARD, f"{place} would need different boards: " +
                        ", ".join(f"{footprint} in {_names(who)}" for footprint, who in footprints.items()))
                for place, footprints in wanted.items() if len(footprints) > 1]
    return {place: next(iter(wanted[place])) for place in sorted(wanted)}, problems


def _names(names: Iterable[str]) -> str:
    return ", ".join(names)

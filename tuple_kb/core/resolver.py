"""Turns a keyboard and one of its builds into a Design, or says everything that is wrong with it."""
from collections import defaultdict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from enum import StrEnum

from tuple_kb.core import geometry
from tuple_kb.core.keyboard import SIDES, Build, Keyboard
from tuple_kb.core.plugin import Kind, Plugin
from tuple_kb.core.signals import JUMPERED, SHARED, SOCKET, Signal, bus_instances, can_carry, hole_for

OVERLAP_MM2 = 0.01      # less than this is rounding, not an overlap


class Rule(StrEnum):
    UNKNOWN = "unknown"                 # a plugin, side or bay that doesn't exist, or of the wrong kind
    PIN_CLASH = "pin-clash"             # two plugins on one signal (a chip select is a signal), or two signals on one pin
    PIN_FUNCTION = "pin-function"       # a signal on a pin that can't carry it
    ADDRESS_CLASH = "address-clash"     # two devices on one I2C address
    FEATURE_MISSING = "feature-missing"
    RAIL_MISSING = "rail-missing"
    RAIL_OVER = "rail-over"
    USB_OVER = "usb-over"
    BAY_FIT = "bay-fit"                 # a module larger than its bay
    PLACE_CLASH = "place-clash"         # keys, bays and controller on top of each other
    MATRIX = "matrix"                   # a position used twice, missing or outside the matrix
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
    used_ma: float
    limit_ma: float


@dataclass(frozen=True)
class Half:
    plugins: tuple[Plugin, ...]
    pins: Mapping[Signal, PinUse]
    rails: Mapping[str, RailUse]
    parts: Mapping[str, str]            # place on the half board: the part fitted there
    jumpers: Mapping[str, bool]         # solder jumper: closed on this half


@dataclass(frozen=True)
class Design:
    keyboard: Keyboard
    build: str
    firmware: str
    pitch: tuple[float, float]
    halves: Mapping[str, Half]
    usb: RailUse
    board: Mapping[str, str]            # place: footprint, the same for every build of the keyboard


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
        parts = {place: p.id for q in on_side for place, p in q.parts.items()}
        halves[side] = Half(on_side, pins, rails, parts, _jumpers(side, on_side, controller, pins))
        found = (*_pin_problems(on_side, controller), *_address_problems(on_side), *_feature_problems(on_side),
                 *_rail_problems(on_side, controller, rails), *_bay_problems(keyboard, side, plugins))
        problems += [Problem(p.rule, f"{side}: {p.text}") for p in found]
    usb = RailUse(sum(r.used_ma for h in halves.values() for r in h.rails.values()), controller.provides.usb_ma)
    if usb.used_ma > usb.limit_ma:
        problems.append(Problem(Rule.USB_OVER, f"both halves draw {usb.used_ma:.0f} mA, USB gives {usb.limit_ma:.0f} mA"))
    problems += _place_problems(keyboard, pitch)
    problems += _matrix_problems(keyboard, matrix, plugins)
    problems += _firmware_problems(sides, controller)
    board, clashes = _board(fitted)
    problems += clashes
    if problems:
        raise ResolveError(what, tuple(problems))
    return Design(keyboard, build, _firmware(controller), pitch, halves, usb, board)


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


def _unknown(keyboard: Keyboard, plugins: Mapping[str, Plugin]) -> Iterator[Problem]:
    wanted = [slot for b in keyboard.builds.values() for slot in _slots(keyboard, b)]
    for side, bays in keyboard.modules.items():
        if side not in SIDES:
            yield Problem(Rule.UNKNOWN, f"modules on '{side}'; the sides are {_names(SIDES)}")
        for bay, module in bays.items():
            wanted.append((Kind.MODULE, module))
            if bay not in keyboard.bays:
                yield Problem(Rule.UNKNOWN, f"{side}: {module} is in bay '{bay}'; the bays are {_names(keyboard.bays)}")
    for kind, name in dict.fromkeys(wanted):
        if name not in plugins:
            yield Problem(Rule.UNKNOWN, f"there is no {kind} plugin '{name}'")
        elif plugins[name].kind != kind:
            yield Problem(Rule.UNKNOWN, f"{name} is a {plugins[name].kind} plugin, used as a {kind}")


def _fitted(keyboard: Keyboard, build: Build, side: str, plugins: Mapping[str, Plugin]) -> tuple[Plugin, ...]:
    names = [name for _, name in _slots(keyboard, build)] + list(keyboard.modules.get(side, {}).values())
    return tuple(plugins[name] for name in names)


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
             pins: Mapping[Signal, PinUse]) -> dict[str, bool]:
    led_kinds = {p.kind for p in plugins if Signal.LED_DATA in p.needs.signals}
    return {"5V": "5V" in controller.provides.rails_ma,
            **{signal.name: signal in pins and pins[signal].hole == hole for signal, hole in JUMPERED.items()},
            "RHS": side == "rhs" and Signal.HAND in pins,
            "LED bypass": Kind.MODULE in led_kinds and Kind.LIGHTING not in led_kinds}


def _pin_problems(plugins: tuple[Plugin, ...], controller: Plugin) -> Iterator[Problem]:
    pins, on_hole, buses = controller.provides.pins, defaultdict(list), defaultdict(dict)
    for signal, users in _users(plugins).items():
        holes, function = SOCKET[signal]
        if len(users) > 1 and signal not in SHARED:
            yield Problem(Rule.PIN_CLASH, f"{' and '.join(users)} both use {signal}")
        hole = hole_for(signal, pins)
        if hole is None:
            yield Problem(Rule.PIN_FUNCTION, f"{', '.join(users)}: {signal} is on {' and '.join(holes)}, "
                                             f"where {controller.id} has no pin")
            continue
        on_hole[hole].append(signal)
        if not can_carry(pins[hole].functions, function):
            yield Problem(Rule.PIN_FUNCTION, f"{', '.join(users)}: {signal} needs '{function}' on {hole}, "
                                             f"which {controller.id} doesn't have there")
        elif "." in function:
            buses[function.split(".")[0]][signal] = bus_instances(pins[hole].functions, function)
    for hole, signals in on_hole.items():
        if len(signals) > 1:
            yield Problem(Rule.PIN_CLASH, f"{' and '.join(signals)} are both on {hole} of {controller.id}")
    for bus, instances in buses.items():
        if not frozenset.intersection(*instances.values()):
            yield Problem(Rule.PIN_FUNCTION, f"{controller.id}: {', '.join(instances)} are not on one {bus} bus")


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


def _draw(plugin: Plugin, keys: int) -> dict[str, float]:
    draw = defaultdict(float, plugin.needs.current_ma)
    for rail, ma in plugin.needs.key_current_ma.items():
        draw[rail] += ma * keys
    return dict(draw)


def _rails(plugins: tuple[Plugin, ...], controller: Plugin, keys: int) -> dict[str, RailUse]:
    return {rail: RailUse(sum(_draw(p, keys).get(rail, 0.0) for p in plugins), limit)
            for rail, limit in controller.provides.rails_ma.items()}


def _rail_problems(plugins: tuple[Plugin, ...], controller: Plugin, rails: Mapping[str, RailUse]) -> Iterator[Problem]:
    for p in plugins:
        for rail in sorted((p.needs.current_ma.keys() | p.needs.key_current_ma.keys()) - rails.keys()):
            yield Problem(Rule.RAIL_MISSING, f"{p.id} needs {rail}, which {controller.id} doesn't provide")
    for rail, use in rails.items():
        if use.used_ma > use.limit_ma:
            yield Problem(Rule.RAIL_OVER, f"{rail} carries {use.used_ma:.0f} mA, the limit is {use.limit_ma:.0f} mA")


def _bay_problems(keyboard: Keyboard, side: str, plugins: Mapping[str, Plugin]) -> Iterator[Problem]:
    for name, module in keyboard.modules.get(side, {}).items():
        box = keyboard.bays[name].box
        if not geometry.box_shape(box).covers(geometry.outline_in_box(plugins[module].outline, box)):
            yield Problem(Rule.BAY_FIT, f"{module} is larger than bay '{name}' ({box.x1 - box.x0:g} x {box.y1 - box.y0:g} mm)")


# ---------------------------------------------------------------- the whole keyboard
def _place_problems(keyboard: Keyboard, pitch: tuple[float, float]) -> Iterator[Problem]:
    places = [(f"key at row {k.row}, column {k.col}", geometry.key_shape(k, pitch)) for k in keyboard.keys]
    places += [(f"bay '{name}'", geometry.box_shape(bay.box)) for name, bay in keyboard.bays.items()]
    places.append(("the controller", geometry.box_shape(keyboard.controller)))
    for i, (name, shape) in enumerate(places):
        for other, other_shape in places[i + 1:]:
            area = shape.intersection(other_shape).area
            if area > OVERLAP_MM2:
                yield Problem(Rule.PLACE_CLASH, f"{name} and {other} overlap by {area:.1f} mm²")


def _matrix_problems(keyboard: Keyboard, matrix: tuple[int, int], plugins: Mapping[str, Plugin]) -> Iterator[Problem]:
    rows, cols = matrix
    users = defaultdict(list)
    for k in keyboard.keys:
        users[k.row, k.col].append(f"the key at {k.x:g}, {k.y:g}")
    for name, bay in keyboard.bays.items():
        if bay.button:
            users[bay.button].append(f"the button of bay '{name}'")
    for (row, col), names in users.items():
        if not (0 <= row < rows and 0 <= col < cols):
            yield Problem(Rule.MATRIX, f"{names[0]} is at row {row}, column {col}, outside the {rows} x {cols} matrix")
        if len(names) > 1:
            yield Problem(Rule.MATRIX, f"{' and '.join(names)} share row {row}, column {col}")
    for side, bays in keyboard.modules.items():
        for name, module in bays.items():
            if plugins[module].needs.button and not keyboard.bays[name].button:
                yield Problem(Rule.MATRIX, f"{side}: {module} has a button, and bay '{name}' has no matrix position for it")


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


def _names(names) -> str:
    return ", ".join(names)

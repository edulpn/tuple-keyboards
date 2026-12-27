"""What a description says, and what it may not say. The limits are those of the module port and of the firmware's C code."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field

from tuple_kb.core.cartridge import actions
from tuple_kb.core.cartridge.actions import LAYERS

LINES = ("GPIO1", "GPIO2", "SCLK", "MOSI", "MISO", "CS")            # the port's lines that are the cartridge's own, by number
ROWS = ("ROW0", "ROW1", "ROW2", "ROW3", "ROW4")
MOVES = ("x", "y", "scroll-x", "scroll-y")
SENSORS = {"pmw3610": LINES, "iqs5xx": LINES[:2], "registers": ()}  # and the lines each uses. In the order of their numbers, from 1
CHIP_ADDRESS = 0x50
MAX_NAME, MAX_KNOBS, MAX_SPEED = 32, 3, 1000
MOST_READ = 16                                                      # bytes, of a sensor's registers


class DescriptionError(ValueError):
    """Says where in the file the mistake is."""


@dataclass(frozen=True)
class Keys:
    columns: tuple[str, ...]
    rows: tuple[str, ...]


@dataclass(frozen=True)
class Knob:
    lines: tuple[str, str]
    pulses: int                                                     # per turn
    detents: int
    pull_ups: bool = False                                          # its board has some. Otherwise the controller's hold its lines high

    @property
    def steps(self) -> int:
        """Changes of its contacts per detent."""
        return 4 * self.pulses // self.detents


@dataclass(frozen=True)
class Axis:
    line: str
    moves: str
    speed: int = 100                                                # percent
    reversed: bool = False


@dataclass(frozen=True)
class Registers:
    """How to read an I2C sensor that the firmware doesn't know. A write is a list of bytes, a single number a wait in ms."""
    address: int
    read: int                                                       # the first register
    count: int                                                      # of bytes
    x: int                                                          # where X is in those bytes
    y: int
    register_bytes: int = 1
    value_bytes: int = 1
    big_endian: bool = False
    unsigned: bool = False
    leans: int = 0                                                  # for a stick: how far it leans at most. 0: the sensor counts movement
    start: tuple[tuple[int, ...] | int, ...] = ()
    after: tuple[tuple[int, ...] | int, ...] = ()                   # writes after every look


@dataclass(frozen=True)
class Sensor:
    kind: str
    turn: int = 0                                                   # degrees clockwise, as it is mounted
    speed: int = 100                                                # percent
    cpi: int = 800                                                  # pmw3610 only
    taps: bool = True                                               # iqs5xx only: a tap clicks, with two fingers on the right
    holds: bool = False                                             # iqs5xx only: a finger that rests a moment holds the button, to drag
    registers: Registers | None = None


@dataclass(frozen=True)
class Pointer:
    scroll_step: int = 64                                           # counts of the sensor per step; less than 0: the other way round
    scroll_layers: tuple[str, ...] = ("fn",)                        # moving scrolls while one of these is on
    typing_ms: int = 0                                              # how long after a key it is left alone


@dataclass(frozen=True)
class Description:
    name: str
    keys: Keys | None = None
    button: bool = False                                            # on COL1 and ROW4, beside the lines above
    knobs: tuple[Knob, ...] = ()
    axes: tuple[Axis, ...] = ()
    sensor: Sensor | None = None
    pointer: Pointer = Pointer()
    lights: int = 0
    layers: Mapping[str, tuple[str, ...]] = field(default_factory=dict)     # what the keys do, then the button, then every knob's two ways

    @property
    def key_count(self) -> int:
        return len(self.keys.columns) * len(self.keys.rows) if self.keys else 0

    @property
    def action_count(self) -> int:
        return self.key_count + self.button + 2 * len(self.knobs)

    @property
    def lines(self) -> dict[str, str]:
        """The line and what uses it."""
        return dict(self._uses())

    def _uses(self) -> Iterator[tuple[str, str]]:
        yield from ((line, "keys.columns") for line in (self.keys.columns if self.keys else ()))
        yield from ((line, f"knobs[{i}]") for i, knob in enumerate(self.knobs) for line in knob.lines)
        yield from ((axis.line, f"axes[{i}]") for i, axis in enumerate(self.axes))
        yield from ((line, "sensor") for line in (SENSORS[self.sensor.kind] if self.sensor else ()))

    def check(self) -> None:
        """Raises the first `DescriptionError`."""
        for problem in self._problems():
            raise DescriptionError(problem)

    def _problems(self) -> Iterator[str]:
        if not 0 < len(self.name.encode()) <= MAX_NAME:
            yield f"name: 1 to {MAX_NAME} bytes, not {len(self.name.encode())}"
        yield from self._line_problems()
        if self.keys:
            yield from _key_problems(self.keys)
        for i, knob in enumerate(self.knobs):
            yield from _knob_problems(f"knobs[{i}]", knob)
        if len(self.knobs) > MAX_KNOBS:
            yield f"knobs: at most {MAX_KNOBS}, not {len(self.knobs)}"
        for i, axis in enumerate(self.axes):
            yield from _axis_problems(f"axes[{i}]", axis)
            if axis.moves in [other.moves for other in self.axes[:i]]:
                yield f"axes[{i}].moves: another axis already moves {axis.moves}"
        if self.sensor:
            yield from _sensor_problems(self.sensor)
        yield from _pointer_problems(self.pointer)
        yield from _number("lights", self.lights, 0, 255)
        yield from self._layer_problems()

    def _line_problems(self) -> Iterator[str]:
        used: dict[str, str] = {}
        for line, user in self._uses():
            if line not in LINES:
                yield f"{user}: '{line}' is not one of the cartridge's lines: {', '.join(LINES)}"
            if line in used:
                yield f"{user}: {line} is already used by {used[line]}"
            used[line] = user

    def _layer_problems(self) -> Iterator[str]:
        for layer, does in self.layers.items():
            if layer not in LAYERS:
                yield f"layers.{layer}: there is no such layer: {', '.join(LAYERS)}"
            if len(does) > self.action_count:
                yield f"layers.{layer}: {len(does)} actions, for {self.action_count} keys and turns"
            for one in does:
                try:
                    actions.number(one)
                except ValueError as problem:
                    yield f"layers.{layer}: {problem}"


def _key_problems(keys: Keys) -> Iterator[str]:
    if not keys.columns or not keys.rows:
        yield "keys: it needs columns and rows"
    for row in keys.rows:
        if row not in ROWS:
            yield f"keys.rows: '{row}' is not a row: {', '.join(ROWS)}"
    if len(set(keys.rows)) < len(keys.rows):
        yield "keys.rows: one of them is there twice"


def _knob_problems(where: str, knob: Knob) -> Iterator[str]:
    yield from _number(f"{where}.pulses", knob.pulses, 1, 1000)
    yield from _number(f"{where}.detents", knob.detents, 1, 1000)
    if knob.detents > 0 and (4 * knob.pulses % knob.detents or not 1 <= knob.steps <= 100):
        yield f"{where}: {knob.pulses} pulses don't fit {knob.detents} detents: four times the pulses is a multiple of the detents"


def _axis_problems(where: str, axis: Axis) -> Iterator[str]:
    if axis.line not in LINES[:2]:
        yield f"{where}.line: only GPIO1 and GPIO2 can measure a voltage, not {axis.line}"
    if axis.moves not in MOVES:
        yield f"{where}.moves: '{axis.moves}' is not one of {', '.join(MOVES)}"
    yield from _number(f"{where}.speed", axis.speed, 1, MAX_SPEED)


def _sensor_problems(sensor: Sensor) -> Iterator[str]:
    if sensor.turn not in (0, 90, 180, 270):
        yield f"sensor.turn: 0, 90, 180 or 270 degrees, not {sensor.turn}"
    yield from _number("sensor.speed", sensor.speed, 1, MAX_SPEED)
    if sensor.kind == "pmw3610" and (sensor.cpi % 200 or not 200 <= sensor.cpi <= 3200):
        yield f"sensor.cpi: 200 to 3200 in steps of 200, not {sensor.cpi}"
    if (sensor.kind == "registers") != bool(sensor.registers):
        yield "sensor: address, read and the like belong to the kind 'registers', which needs them"
    if sensor.registers:
        yield from _register_problems(sensor.registers)


def _register_problems(registers: Registers) -> Iterator[str]:
    yield from _number("sensor.address", registers.address, 0x08, 0x77)
    if registers.address == CHIP_ADDRESS:
        yield f"sensor.address: 0x{CHIP_ADDRESS:02X} is the memory chip's"
    for what, size in (("register-bytes", registers.register_bytes), ("value-bytes", registers.value_bytes)):
        yield from _number(f"sensor.{what}", size, 1, 2)
    yield from _number("sensor.read", registers.read, 0, 0xFFFF if registers.register_bytes == 2 else 0xFF)
    yield from _number("sensor.count", registers.count, 1, MOST_READ)
    for what, at in (("x", registers.x), ("y", registers.y)):
        yield from _number(f"sensor.{what}", at, 0, registers.count - registers.value_bytes)
    yield from _number("sensor.leans", registers.leans, 0, 0xFFFF)
    for what, writes in (("start", registers.start), ("after", registers.after)):
        for i, write in enumerate(writes):
            yield from _write_problems(f"sensor.{what}[{i}]", write)


def _write_problems(where: str, write: tuple[int, ...] | int) -> Iterator[str]:
    if isinstance(write, int):
        yield from _number(f"{where}: a wait in ms", write, 1, 255)
    elif not 0 < len(write) <= 32:
        yield f"{where}: 1 to 32 bytes, not {len(write)}"
    else:
        for byte in write:
            yield from _number(where, byte, 0, 255)


def _pointer_problems(pointer: Pointer) -> Iterator[str]:
    yield from _number("pointer.scroll-step", pointer.scroll_step, -10000, 10000)
    if pointer.scroll_step == 0:
        yield "pointer.scroll-step: 0 counts are no step"
    yield from _number("pointer.typing-ms", pointer.typing_ms, 0, 10000)
    for layer in pointer.scroll_layers:
        if layer not in LAYERS:
            yield f"pointer.scroll-layers: there is no layer '{layer}': {', '.join(LAYERS)}"


def _number(where: str, value: int, least: int, most: int) -> Iterator[str]:
    if not least <= value <= most:
        yield f"{where}: {least} to {most}, not {value}"

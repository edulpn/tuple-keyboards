"""The bytes in the memory chip: a header, then records of a tag, a length and the data. A tag that a firmware doesn't know is skipped.

The header: `TC`, the format's number, a spare byte, the length of it all and a CRC-16 of everything but itself. Numbers have their lower
byte first. `build/firmware/cartridge/core/description.c` reads the same.
"""
import struct
from collections.abc import Iterator
from enum import IntEnum

from tuple_kb.core.cartridge import actions
from tuple_kb.core.cartridge.description import (
    LAYERS,
    LINES,
    MOVES,
    ROWS,
    SENSORS,
    Axis,
    Description,
    DescriptionError,
    Keys,
    Knob,
    Pointer,
    Registers,
    Sensor,
)

MAGIC, FORMAT, HEADER, MOST = b"TC", 1, struct.Struct("<2sBxHH"), 1024
SENSOR = "<BBHHB"                       # its record


class Tag(IntEnum):
    NAME, KEYS, BUTTON, KNOB, AXIS, SENSOR, REGISTERS, POINTER, LIGHTS, LAYER = range(1, 11)


class Flag(IntEnum):
    TWO_BYTE_REGISTER, TWO_BYTE_VALUE, BIG_ENDIAN, LEANS, UNSIGNED = (1 << i for i in range(5))


def crc16(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE."""
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


def encode(description: Description) -> bytes:
    description.check()
    body = b""
    for tag, data in _records(description):
        if len(data) > 255:
            raise DescriptionError(f"{tag.name.lower()}: {len(data)} bytes, and a record holds 255")
        body += bytes((tag, len(data))) + data
    length = HEADER.size + len(body)
    if length > MOST:
        raise DescriptionError(f"{length} bytes, and the firmware reads {MOST}")
    start = HEADER.pack(MAGIC, FORMAT, length, 0)[:-2]
    return start + struct.pack("<H", crc16(start + body)) + body


def _records(of: Description) -> Iterator[tuple[Tag, bytes]]:
    yield Tag.NAME, of.name.encode()
    if of.keys:
        yield Tag.KEYS, bytes((len(of.keys.columns), *map(LINES.index, of.keys.columns), *map(ROWS.index, of.keys.rows)))
    if of.button:
        yield Tag.BUTTON, b""
    for knob in of.knobs:
        yield Tag.KNOB, bytes((*map(LINES.index, knob.lines), knob.steps, knob.pull_ups))
    for axis in of.axes:
        yield Tag.AXIS, struct.pack("<BBBH", LINES.index(axis.line), MOVES.index(axis.moves), axis.reversed, axis.speed)
    if of.sensor:
        kind = list(SENSORS).index(of.sensor.kind) + 1
        yield Tag.SENSOR, struct.pack(SENSOR, kind, of.sensor.turn // 90, of.sensor.speed, of.sensor.cpi,
                                       of.sensor.taps | of.sensor.holds << 1)
        if of.sensor.registers:
            yield Tag.REGISTERS, _registers(of.sensor.registers)
    if of.sensor or of.axes:
        layers = sum(1 << LAYERS.index(layer) for layer in of.pointer.scroll_layers)
        yield Tag.POINTER, struct.pack("<hBH", of.pointer.scroll_step, layers, of.pointer.typing_ms)
    if of.lights:
        yield Tag.LIGHTS, bytes((of.lights,))
    for layer, does in of.layers.items():
        yield Tag.LAYER, bytes((LAYERS.index(layer),)) + b"".join(struct.pack("<BH", *actions.number(one)) for one in does)


def _registers(of: Registers) -> bytes:
    flags = {Flag.TWO_BYTE_REGISTER: of.register_bytes == 2, Flag.TWO_BYTE_VALUE: of.value_bytes == 2, Flag.BIG_ENDIAN: of.big_endian,
             Flag.LEANS: of.leans, Flag.UNSIGNED: of.unsigned}
    head = struct.pack(">BBH", of.address, sum(flag for flag, on in flags.items() if on), of.read)
    head += struct.pack("<BBBH", of.count, of.x, of.y, of.leans) + bytes((len(of.start),))
    return head + b"".join(bytes((0, one)) if isinstance(one, int) else bytes((len(one), *one)) for one in (*of.start, *of.after))


def length_of(data: bytes) -> int:
    """Of a whole description, from its header."""
    if len(data) < HEADER.size or data[:2] != MAGIC:
        raise DescriptionError("there is no description in this")
    _, number, length, _ = HEADER.unpack_from(data)
    if number != FORMAT:
        raise DescriptionError(f"format {number}: this program knows format {FORMAT}")
    if not HEADER.size <= length <= MOST:
        raise DescriptionError("the description is damaged")
    return length


def decode(data: bytes) -> Description:
    """What is in a chip. Knobs come back with their smallest pulses and detents, as only what is between two detents is kept."""
    length, (crc,) = length_of(data), struct.unpack_from("<H", data, HEADER.size - 2)
    if length > len(data) or crc16(data[HEADER.size:length], crc16(data[:HEADER.size - 2])) != crc:
        raise DescriptionError("the description is damaged")
    records: dict[int, list[bytes]] = {}
    at = HEADER.size
    while at < length:
        tag, size = data[at], data[at + 1]
        records.setdefault(tag, []).append(data[at + 2:at + 2 + size])
        at += 2 + size
    try:
        return _description(records)
    except (struct.error, IndexError, KeyError, ValueError) as problem:
        raise DescriptionError("the description uses something that this program doesn't know: is it older than the one that wrote it?"
                               ) from problem


def _description(records: dict[int, list[bytes]]) -> Description:
    def one(tag: Tag) -> bytes | None:
        return records[tag][-1] if tag in records else None

    keys, sensor, pointer = one(Tag.KEYS), one(Tag.SENSOR), one(Tag.POINTER)
    return Description(
        name=(one(Tag.NAME) or b"").decode(),
        keys=Keys(tuple(LINES[i] for i in keys[1:1 + keys[0]]), tuple(ROWS[i] for i in keys[1 + keys[0]:])) if keys else None,
        button=Tag.BUTTON in records,
        knobs=tuple(Knob((LINES[a], LINES[b]), steps, 4, bool(pulled)) for a, b, steps, pulled in records.get(Tag.KNOB, [])),
        axes=tuple(_axis(data) for data in records.get(Tag.AXIS, [])),
        sensor=_sensor(sensor, one(Tag.REGISTERS)) if sensor else None,
        pointer=_pointer(pointer) if pointer else Pointer(),
        lights=(one(Tag.LIGHTS) or b"\0")[0],
        layers={LAYERS[data[0]]: tuple(actions.name(*struct.unpack_from("<BH", data, at)) for at in range(1, len(data), 3))
                for data in records.get(Tag.LAYER, [])},
    )


def _axis(data: bytes) -> Axis:
    line, moves, backwards, speed = struct.unpack("<BBBH", data)
    return Axis(LINES[line], MOVES[moves], speed, bool(backwards))


def _pointer(data: bytes) -> Pointer:
    step, layers, typing_ms = struct.unpack("<hBH", data)
    return Pointer(step, tuple(layer for i, layer in enumerate(LAYERS) if layers >> i & 1), typing_ms)


def _sensor(data: bytes, registers: bytes | None) -> Sensor:
    kind, turn, speed, cpi, gestures = struct.unpack(SENSOR, data)
    return Sensor(list(SENSORS)[kind - 1], 90 * turn, speed, cpi, bool(gestures & 1), bool(gestures & 2),
                  _decode_registers(registers) if registers else None)


def _decode_registers(data: bytes) -> Registers:
    address, flags, read = struct.unpack_from(">BBH", data)
    count, x, y, leans, starts = struct.unpack_from("<BBBHB", data, 4)
    writes, at = [], 10
    while at < len(data):
        size = data[at]
        writes.append(tuple(data[at + 1:at + 1 + size]) if size else data[at + 1])
        at += 1 + (size or 1)
    return Registers(address, read, count, x, y, 2 if flags & Flag.TWO_BYTE_REGISTER else 1, 2 if flags & Flag.TWO_BYTE_VALUE else 1,
                     bool(flags & Flag.BIG_ENDIAN), bool(flags & Flag.UNSIGNED), leans, tuple(writes[:starts]), tuple(writes[starts:]))

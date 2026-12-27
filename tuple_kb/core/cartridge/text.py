"""Reads a description that people write: a TOML file. `docs/module-description.md` has every field."""
import tomllib
from collections.abc import Mapping
from dataclasses import fields
from pathlib import Path
from types import UnionType
from typing import Any, get_args, get_origin

from tuple_kb.core.cartridge.actions import BELOW
from tuple_kb.core.cartridge.description import SENSORS, Axis, Description, DescriptionError, Keys, Knob, Pointer, Registers, Sensor

OWN = {"pmw3610": ("cpi",), "iqs5xx": ("taps", "holds")}             # what only one kind of sensor has


def load(path: Path) -> Description:
    try:
        return parse(path.read_text())
    except DescriptionError as problem:
        raise DescriptionError(f"{path}: {problem}") from None


def parse(text: str) -> Description:
    try:
        given = tomllib.loads(text)
    except tomllib.TOMLDecodeError as problem:
        raise DescriptionError(str(problem)) from None
    _known("", given, {"name", "button", "lights", "keys", "knobs", "axes", "sensor", "pointer", "layers"})
    keys = _record("keys", Keys, _table("keys", given["keys"])) if "keys" in given else None
    parts = Description(
        name=_typed("name", given.get("name"), str), keys=keys, button=_typed("button", given.get("button", False), bool),
        knobs=tuple(_record(f"knobs[{i}]", Knob, one) for i, one in enumerate(_tables("knobs", given))),
        axes=tuple(_record(f"axes[{i}]", Axis, one) for i, one in enumerate(_tables("axes", given))),
        sensor=_sensor(_table("sensor", given["sensor"])) if "sensor" in given else None,
        pointer=_record("pointer", Pointer, _table("pointer", given.get("pointer", {}))),
        lights=_typed("lights", given.get("lights", 0), int),
    )
    layers = {name: _layer(f"layers.{name}", parts, layer) for name, layer in _table("layers", given.get("layers", {})).items()}
    done = Description(**{one.name: getattr(parts, one.name) for one in fields(parts)} | {"layers": layers})
    done.check()
    return done


def _sensor(given: Mapping[str, Any]) -> Sensor:
    kind = given.get("kind")
    if kind not in SENSORS:
        raise DescriptionError(f"sensor.kind: '{kind}' is not one of {', '.join(SENSORS)}")
    own = {"kind", "turn", "speed", *OWN.get(kind, ())}
    if kind != "registers":
        _known("sensor", given, own)
    rest = {key: value for key, value in given.items() if key not in own}
    registers = _record("sensor", Registers, rest) if kind == "registers" else None
    return _record("sensor", Sensor, {key: value for key, value in given.items() if key in own}, registers=registers)


def _layer(where: str, parts: Description, given: Mapping[str, Any]) -> tuple[str, ...]:
    """In the chip's order: the keys, the button, and every knob turned left and right."""
    _known(where, _table(where, given), {"keys", "button", "knobs"})
    keys = _typed(f"{where}.keys", given.get("keys", ""), str).split() or [BELOW] * parts.key_count
    if len(keys) != parts.key_count:
        raise DescriptionError(f"{where}.keys: {len(keys)} keys, and the cartridge has {parts.key_count}")
    if "button" in given and not parts.button:
        raise DescriptionError(f"{where}.button: the cartridge has none, or 'button = true' is missing")
    turns = given.get("knobs", [[BELOW, BELOW]] * len(parts.knobs))
    if not isinstance(turns, list) or len(turns) != len(parts.knobs) or any(not _is_a_pair(both) for both in turns):
        raise DescriptionError(f"{where}.knobs: turned left and turned right, for each of the {len(parts.knobs)} knobs")
    does = [*keys, *([_typed(f"{where}.button", given.get("button", BELOW), str)] if parts.button else []),
            *(one for both in turns for one in both)]
    while does and does[-1] == BELOW:
        does.pop()
    return tuple(does)


def _is_a_pair(both) -> bool:
    return isinstance(both, list) and len(both) == 2 and all(isinstance(one, str) for one in both)


def _table(where: str, given) -> Mapping[str, Any]:
    if not isinstance(given, Mapping):
        raise DescriptionError(f"{where}: this is a table of its own, below a line [{where}] with single brackets")
    return given


def _tables(where: str, given: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    found = given.get(where, [])
    if not isinstance(found, list) or not all(isinstance(one, Mapping) for one in found):
        raise DescriptionError(f"{where}: each is a table of its own, below a line [[{where}]] with double brackets")
    return found


def _record(where: str, kind: type, given: Mapping[str, Any], **more):
    """A dataclass from a table, whose keys are its fields with `-` for `_`."""
    names = {_key(one.name): one for one in fields(kind)}
    _known(where, given, set(names))
    values = {names[key].name: _typed(f"{where}.{key}", value, names[key].type) for key, value in given.items()}
    try:
        return kind(**values, **more)
    except TypeError:
        needed = [key for key in names if key not in given and names[key].name not in more and _needed(names[key])]
        raise DescriptionError(f"{where}: {', '.join(needed)} missing") from None


def _needed(field) -> bool:
    return field.default is field.default_factory                   # both are "missing"


def _key(name: str) -> str:
    return name.replace("_", "-")


def _typed(where: str, value, kind):
    """The value, with tuples for its lists, if it is what a field's annotation says."""
    if get_origin(kind) is tuple and isinstance(value, list):
        inner = get_args(kind)
        if inner[-1] is ... or len(inner) == len(value):
            return tuple(_typed(f"{where}[{i}]", one, inner[0]) for i, one in enumerate(value))
    elif isinstance(kind, UnionType):
        return _typed(where, value, int if isinstance(value, int) else get_args(kind)[0])
    elif isinstance(kind, type) and isinstance(value, kind) and (kind is bool or not isinstance(value, bool)):
        return value
    raise DescriptionError(f"{where}: {'missing' if value is None else f'{value!r} is not {_wanted(kind)}'}")


def _wanted(kind) -> str:
    if get_origin(kind) is tuple:
        inner = get_args(kind)
        return "a list" if inner[-1] is ... else f"a list of {len(inner)}"
    return {int: "a whole number", str: "a text", bool: "true or false"}[kind]


def _known(where: str, given: Mapping[str, Any], names: set[str]) -> None:
    for key in given:
        if key not in names:
            raise DescriptionError(f"{where + ': ' if where else ''}'{key}' is not one of {', '.join(sorted(names))}")

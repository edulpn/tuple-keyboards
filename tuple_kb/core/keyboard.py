"""What a keyboard is: keys, bays, builds and modules, as data. Plugins are named by id."""
from collections.abc import Mapping
from dataclasses import dataclass, field

SIDES = ("lhs", "rhs")


@dataclass(frozen=True)
class Key:
    """A key of the lhs, seen from above. The rhs is the same board turned over."""
    x: float                # centre, in key pitches: +x towards the other half, +y away from you
    y: float
    row: int                # matrix position
    col: int
    rot: float = 0.0        # degrees, counter-clockwise
    w: float = 1.0          # size, in key pitches
    h: float = 1.0


@dataclass(frozen=True)
class Box:
    """A rectangle in mm, in the lhs's frame."""
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(frozen=True)
class Bay:
    box: Box
    button: tuple[int, int] | None = None       # matrix position of its module's push button


@dataclass(frozen=True)
class Build:
    controller: str
    link: str
    lighting: str | None = None
    power: str | None = None


@dataclass(frozen=True)
class Keyboard:
    id: str
    title: str
    switch: str
    matrix: str
    keys: tuple[Key, ...]
    controller: Box
    bays: Mapping[str, Bay]
    builds: Mapping[str, Build]
    modules: Mapping[str, Mapping[str, str]] = field(default_factory=dict)     # side: bay: plugin

"""What a keyboard is: keys, bays, builds and modules, as data. Plugins are named by id."""
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from tuple_kb.core.board import Hole, Text, Wire
from tuple_kb.core.firmware import Layer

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
class Place:
    """Where a part sits on the half board, in the lhs's frame."""
    x: float
    y: float
    turn: float = 0.0       # degrees, counter-clockwise


@dataclass(frozen=True)
class Exit:
    """How a row or column gets from beside the last column to the controller: sideways on face F, up on face B at `x`."""
    pin: str
    x: float
    rise_x: float = 0.0     # first up to `rise` on face F, where the way along is taken
    rise: float | None = None


@dataclass(frozen=True)
class Bay:
    box: Box
    opening: Hole | None = None                 # through the half board, for modules that reach down past it


@dataclass(frozen=True)
class Build:
    controller: str
    link: str
    lighting: str | None = None
    power: str | None = None
    modules: Mapping[str, Mapping[str, str]] = field(default_factory=dict)     # side: bay: plugin


@dataclass(frozen=True)
class LidScrew:
    """M2, from above into the frame, through a tab of the lid."""
    at: tuple[float, float]
    lid: float                              # degrees: where the lid is, seen from the screw
    notch: bool = True                      # the lid leaves room for the frame round it, unless enough of the frame is there already


@dataclass(frozen=True)
class Case:
    tent: float                             # degrees it raises the inner side by
    plate_ends: float                       # x: the board goes on to the inner side without the plate, under the lid
    lid_screws: tuple[LidScrew, ...]
    pillars: tuple[tuple[float, float], ...]        # with a foam pad on top, under the part of the board without the plate
    battery: tuple[float, float]            # the middle of its place on the floor
    feet: tuple[tuple[float, float], ...]   # stick-on, where a ring under the floor shows them


@dataclass(frozen=True)
class Keyboard:
    id: str
    title: str
    switch: str
    matrix: str
    keys: tuple[Key, ...]
    controller: Box
    places: Mapping[str, Place]             # every part that isn't a key's
    outline: tuple[Box, ...]                # the board's outline besides the keys
    led_order: tuple[int, ...]              # the keys by index, as the LED data runs
    exits: Mapping[str, Exit]               # by net
    apart: frozenset[tuple[int, int]]       # (row, column) of the keys outside the grid, which `wires` joins to it
    screws: tuple[tuple[float, float], ...] # M2, through the board into the plate
    texts: tuple[Text, ...]                 # what is printed on the board
    wires: tuple[Wire, ...]                 # the copper that isn't the keys'
    bays: Mapping[str, Bay]
    case: Case
    builds: Mapping[str, Build]
    layers: tuple[Layer, ...]               # the default keymap, from the one that is always on

    def with_modules(self, build: str, modules: Mapping[str, str]) -> tuple["Keyboard", str]:
        """With one more build, and its name: like that one, but for these modules, by side, each in the half's first bay. The others
        stay, as the half board has room for the parts of all of them."""
        if not modules:
            return self, build
        name, found = build, self.builds[build]
        for side, module in modules.items():
            name += f"-{side}-{module}"
            found = replace(found, modules={**found.modules, side: {**found.modules.get(side, {}), next(iter(self.bays)): module}})
        return replace(self, builds={**self.builds, name: found}), name

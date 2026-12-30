"""What a plugin is: a controller, a switch type, a module and so on, described as data."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from tuple_kb.core import values as v
from tuple_kb.core.carrier import Carrier
from tuple_kb.core.firmware import Contact, Encoder, Fragment, Pointer, Screen
from tuple_kb.core.parts import Item, Part
from tuple_kb.core.signals import Signal
from tuple_kb.core.solids import XYZ, Cylinder, Shape, Step


class Kind(StrEnum):
    CONTROLLER = "controller"
    MATRIX = "matrix"
    SWITCH = "switch"
    LIGHTING = "lighting"
    LINK = "link"
    POWER = "power"
    MODULE = "module"


@dataclass(frozen=True)
class ChipPin:
    name: str                       # the chip's own name: "GP4", "P0.22"
    functions: frozenset[str]       # "digital", "fast", "analog", "spi0.miso", ... (see core/signals.py)


@dataclass(frozen=True)
class Dimmed:
    """What LEDs are kept to beside a module that draws a lot."""
    brightness: int
    key_current_ma: Mapping[str, float]


@dataclass(frozen=True)
class Needs:
    signals: tuple[Signal, ...] = ()
    fast: tuple[Signal, ...] = ()                                       # those of them it changes faster than 10 kHz
    current_ma: Mapping[str, float] = field(default_factory=dict)       # rail: the most one half draws
    key_current_ma: Mapping[str, float] = field(default_factory=dict)   # the same, per key
    brightness: int = 255                                               # of 255: the LEDs' most, which that counts with
    i2c: tuple[int, ...] = ()                                           # its addresses
    features: frozenset[str] = frozenset()                              # what another plugin has to provide
    dimmed: Dimmed | None = None                                        # instead, while a module in either half `dims_leds`


@dataclass(frozen=True)
class Provides:
    pins: Mapping[str, ChipPin] = field(default_factory=dict)           # hole (core/signals.py): chip pin
    rails_ma: Mapping[str, float] = field(default_factory=dict)         # rail: the most one half may draw
    usb_ma: float = 0.0                                                 # the most it may take from USB
    charge_ma: float = 0.0                                              # what charging its battery adds to that
    features: frozenset[str] = frozenset()
    matrix: tuple[int, int] | None = None                               # rows, columns
    pitch: tuple[float, float] | None = None                            # mm between keys, across and along


@dataclass(frozen=True)
class Print:
    """A printed part of a module besides the lid, where it goes in the module's frame, and the side of it that is up in the printer."""
    steps: tuple[Step, ...]
    up: XYZ = (0.0, 0.0, 1.0)
    count: int = 1
    inserts: tuple[Cylinder, ...] = ()                                  # the holes for heat-set inserts in it
    grips: tuple[Shape, ...] = ()                                       # thin ribs, added last: they press into what they hold on to
    fitted: bool = True                                                 # it stays in the module. Not a tool, nor one of two to choose from
    looks_like: str = ""                                                # the pictures show it, in the colour of the "lid" or "module"

    def whole(self) -> tuple[Step, ...]:
        return (*self.steps, Step("add", self.grips)) if self.grips else self.steps


@dataclass(frozen=True)
class Body:
    """What a module needs from the lid it hangs under, from the bay's middle and up from the lid's top, in mm. The lid is 2 mm."""
    lid_add: tuple[Shape, ...] = ()
    lid_cut: tuple[Shape, ...] = ()
    inserts: tuple[Cylinder, ...] = ()                                  # the holes for heat-set inserts in what it adds
    board: float = 0.0                                                  # the top of its own board
    fills: tuple[Shape, ...] = ()                                       # what else it takes up
    prints: Mapping[str, Print] = field(default_factory=dict)           # by name
    cable: tuple[Shape, ...] = ()                                       # where its cable runs, if not on top of the half board
    seen: tuple[Shape, ...] = ()                                        # what else stands on top of the lid, for the pictures
    metal: tuple[Shape, ...] = ()                                       # the same, in the colours of these
    glass: tuple[Shape, ...] = ()


@dataclass(frozen=True)
class Plugin:
    id: str
    kind: Kind
    title: str
    firmware: Mapping[str, Fragment]                                    # "qmk", "zmk": what it works with, and what it adds there
    needs: Needs = Needs()
    provides: Provides = Provides()
    parts: Mapping[str, Part] = field(default_factory=dict)             # place on the half board: the part there
    items: tuple[Item, ...] = ()                                        # what else to buy for it
    outline: tuple[tuple[float, float], ...] = ()                       # a module's shape in mm, about its centre
    carrier: Carrier | None = None                                      # a module's own board
    body: Body | None = None                                            # a module's shapes in the case
    encoder: Encoder | None = None                                      # a module's knob
    pointer: Pointer | None = None                                      # what moves the pointer on it
    screen: Screen | None = None                                        # the display on it
    keys: tuple[Contact, ...] = ()                                    # and its keys
    chip_keys: int = 0                                                  # or as many that its own controller reports
    sliders: int = 0                                                    # how many, on its ADC's inputs from 0 on, from the left
    keymap: Mapping[str, str] = field(default_factory=dict)             # layer: what the keys do, unless the keyboard's keymap says it

    @property
    def dims_leds(self) -> bool:
        """A module that draws so much that the LEDs under the keys, in both halves, have to leave it some of the supply."""
        return sum(self.needs.current_ma.values()) > v.MODULE_MA_BESIDE_LEDS

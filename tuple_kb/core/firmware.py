"""What a plugin adds to a keyboard's firmware, and what a keyboard's keys do. As data and text; `build/firmware` puts it together.

In a fragment's text `$gpio1` stands for the pin that signal is on, written the way that firmware writes pins. A signal's `-` becomes
`_`: `$link_tx`.
"""
from collections.abc import Mapping
from dataclasses import dataclass, field

from tuple_kb.core.signals import Signal


@dataclass(frozen=True)
class Encoder:
    a: Signal
    b: Signal
    pulses: int                     # per turn
    detents: int


@dataclass(frozen=True)
class ModuleKey:
    """A key on a module's own board, with a diode from its column to its row, and its place in mm from the bay's middle."""
    row: Signal                     # one of the port's five
    col: Signal                     # COL1, which is free with ROW4 only, or any line of the port that the module doesn't use otherwise
    x: float = 0.0
    y: float = 0.0
    knob: bool = False              # it is pressed by pushing the knob


@dataclass(frozen=True)
class Pointer:
    """What moves the pointer on a module. The code that runs it is in `build/firmware/pointing`, the same for both firmwares."""
    sensor: str                     # a driver in its `core`: "pmw3610", "iqs5xx"
    scroll_step: int                # counts of the sensor that scroll by one step
    turn: int = 0                   # degrees clockwise, in steps of 90: how the sensor sits on the module
    cpi: int = 0                    # counts per inch, for a sensor that can be told
    speed: int = 100                # percent of the sensor's, to start with: keys change it
    scroll_layers: tuple[str, ...] = ()     # the layers in which moving scrolls
    slow_layers: tuple[str, ...] = ()       # and those in which it moves slowly, to aim
    typing_ms: int = 200            # how long after a key it does nothing, as the hand may only have brushed it
    taps: bool = False              # whether a tap is a click


@dataclass(frozen=True)
class Screen:
    """An SSD1306 on I2C, the right way up as the module goes in on the lhs. What it shows is up to the firmware's side of this."""
    width: int                      # dots
    height: int
    address: int = 0x3C


@dataclass(frozen=True)
class Qmk:
    keyboard: Mapping = field(default_factory=dict)             # what it adds to keyboard.json
    rules: Mapping[str, str] = field(default_factory=dict)      # to rules.mk
    defines: Mapping[str, str] = field(default_factory=dict)    # to config.h
    code: str = ""                                              # C, for both halves


@dataclass(frozen=True)
class Zmk:
    config: Mapping[str, str] = field(default_factory=dict)     # Kconfig, for both halves
    main: Mapping[str, str] = field(default_factory=dict)       # Kconfig for the half that talks to the computer, whichever has the part
    both: str = ""                                              # devicetree of both halves


Fragment = Qmk | Zmk


@dataclass(frozen=True)
class Layer:
    """What every key does while the layer is on, as names from `build/firmware/keycodes.py`. The keys are in reading order: a row of
    the lhs, the same row of the rhs, then the next one. `___` is what the layer below does, `xxx` nothing, `@name` holds a layer, and
    `Enter/@name` is Enter when it is tapped and the layer while it is held."""
    name: str
    keys: str
    knob: tuple[str, str, str] = ("___", "___", "___")          # turned left, turned right, pressed: on whichever half it is
    for_pointer: bool = False                   # without a pointing module nothing holds it: `Enter/@name` is just Enter
    modules: Mapping[str, str] = field(default_factory=dict)    # plugin: what the keys on it do, in reading order, if not its own keymap

"""What a plugin adds to a keyboard's firmware, and what a keyboard's keys do. As data and text; `build/firmware` puts it together.

In a fragment's text `$gpio1` stands for the pin that signal is on, written the way that firmware writes pins, and `$SIDE` for the
half it is on, LEFT or RIGHT. A signal's `-` becomes `_`: `$link_tx`. In ZMK, `$gpio1_port` and `$gpio1_number` are the two parts of
the pin's name. `$layer_mouse` is that layer's number, and `$positions_mouse` the numbers of the keys that do something in it.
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
class Qmk:
    keyboard: Mapping = field(default_factory=dict)             # what it adds to keyboard.json
    rules: Mapping[str, str] = field(default_factory=dict)      # to rules.mk
    defines: Mapping[str, str] = field(default_factory=dict)    # to config.h
    code: str = ""                                              # C, for both halves
    setup: str = ""                                             # C that its own half runs first of all
    turned: Mapping[str, str] = field(default_factory=dict)     # defines for a module on the rhs, which goes in turned by half a turn


@dataclass(frozen=True)
class Zmk:
    config: Mapping[str, str] = field(default_factory=dict)     # Kconfig, for both halves
    main: Mapping[str, str] = field(default_factory=dict)       # Kconfig for the half that talks to the computer, whichever has the part
    own: Mapping[str, str] = field(default_factory=dict)        # Kconfig for the half that has the part: the other knows no such driver
    both: str = ""                                              # devicetree of both halves
    half: str = ""                                              # and of its own half only
    turned: str = ""                                            # the same, for a module on the rhs
    includes: tuple[str, ...] = ()                              # headers its devicetree needs
    pointer: str = ""                                           # the label of its node, if it moves the pointer
    listens: str = ""                                           # what the node that listens to it does with that, on the USB half
    listener: str = ""                                          # and devicetree beside that node
    source: tuple[str, str, str] | None = None                  # a driver from elsewhere: owner, repository, commit


Fragment = Qmk | Zmk


@dataclass(frozen=True)
class Layer:
    """What every key does while the layer is on, as names from `build/firmware/keycodes.py`. The keys are in reading order: a row of
    the lhs, the same row of the rhs, then the next one. `___` is what the layer below does, `xxx` nothing, `@name` holds a layer."""
    name: str
    keys: str
    knobs: Mapping[str, tuple[str, str, str]] = field(default_factory=dict)     # side: turned left, turned right, pressed
    module: str = ""                # the plugin that switches it on. A build without that module leaves the layer out

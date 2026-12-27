"""What a plugin adds to a keyboard's firmware, and what a keyboard's keys do. As data and text; `build/firmware` puts it together.

In a fragment's text `$led_data` stands for the pin that signal is on, written the way that firmware writes pins; a signal's `-` becomes
`_`. A module adds nothing: what the firmware has to know of it is in its `cartridge.toml`, which goes into its memory chip.
"""
from collections.abc import Mapping
from dataclasses import dataclass, field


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
    the lhs, the same row of the rhs, then the next one. `___` is what the layer below does, `xxx` nothing, `@name` holds a layer.
    What is on a cartridge isn't in here: its description says what it does."""
    name: str
    keys: str

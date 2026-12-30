from pathlib import Path

from tuple_kb.core import parts
from tuple_kb.core.firmware import Qmk
from tuple_kb.core.plugin import Dimmed, Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

WHITE_MA, DARK_MA = 36.0, 1.0       # one LED at full white, and when dark
BRIGHTNESS_CAP = 20                 # of 255
DIMMED = 12                         # the same beside a module that draws a lot, as one supply is for all of it


def _key_current(brightness: int) -> dict[str, float]:
    return {"5V": DARK_MA + WHITE_MA * brightness / 255}


PLUGIN = Plugin(
    id="sk6812-mini-e",
    kind=Kind.LIGHTING,
    title="one SK6812 MINI-E per key",
    firmware={"qmk": Qmk({
        "features": {"rgb_matrix": True},
        "ws2812": {"pin": "$led_data", "driver": "vendor"},
        "rgb_matrix": {
            "driver": "ws2812", "max_brightness": BRIGHTNESS_CAP, "val_steps": BRIGHTNESS_CAP // 5, "sleep": True,
            "default": {"animation": "solid_color", "val": BRIGHTNESS_CAP, "sat": 80},
            "animations": {name: True for name in ("breathing", "cycle_left_right", "cycle_pinwheel", "rainbow_moving_chevron",
                                                   "solid_reactive_simple", "typing_heatmap")},
        },
    }, defines={"SPLIT_TRANSACTION_IDS_KB": "TUPLE_DIMS", "DIMMED_BRIGHTNESS": str(DIMMED)},
        code="\n" + (Path(__file__).parent / "lights.c").read_text())},
    needs=Needs(signals=(S.LED_DATA,), brightness=BRIGHTNESS_CAP, key_current_ma=_key_current(BRIGHTNESS_CAP),
                dimmed=Dimmed(DIMMED, _key_current(DIMMED))),
    parts={"key-leds": parts.LED, "led-buffer": parts.LED_BUFFER, "led-buffer-capacitor": parts.LED_CAPACITOR,
           "led-resistor": parts.LED_RESISTOR, "led-capacitors": parts.LED_CAPACITOR},
)

from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

WHITE_MA, DARK_MA = 36.0, 1.0       # one LED at full white, and when dark
BRIGHTNESS_CAP = 20                 # of 255. The firmware phase moves it into the plugin's firmware settings

PLUGIN = Plugin(
    id="sk6812-mini-e",
    kind=Kind.LIGHTING,
    title="one SK6812 MINI-E per key",
    firmware=frozenset({"qmk"}),
    needs=Needs(signals=(S.LED_DATA,), key_current_ma={"5V": DARK_MA + WHITE_MA * BRIGHTNESS_CAP / 255}),
    parts={"key-leds": parts.LED, "led-buffer": parts.LED_BUFFER, "led-buffer-capacitor": parts.LED_CAPACITOR,
           "led-resistor": parts.LED_RESISTOR, "led-capacitors": parts.LED_CAPACITOR},
)

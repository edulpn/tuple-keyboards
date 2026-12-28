from dataclasses import replace

from plugins.modules.trackball_34.board import CARRIER
from plugins.modules.trackball_34.body import BODY
from tuple_kb.core import parts
from tuple_kb.core.firmware import Pointer, Qmk, Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

PLUGIN = Plugin(
    id="trackball-34",
    kind=Kind.MODULE,
    title="34 mm trackball",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    needs=Needs(signals=(S.SCLK, S.MOSI, S.MISO, S.MODULE_CS, S.GPIO1, S.GPIO2), fast=(S.SCLK, S.MOSI, S.MISO),
                current_ma={"3V3": 5.0}),                       # an allowance: the sensor draws 0.6 mA while the ball moves
    parts=parts.FOR_A_MODULE,
    carrier=CARRIER,
    body=BODY,
    # Upside down on its board, so both of its axes run backwards. The sensor counts finely, so that slow aiming is smooth: at half its
    # speed one turn of the ball is 3400 dots, and it scrolls by one step in 2 mm
    pointer=Pointer("pmw3610", turn=180, cpi=1600, speed=50, scroll_step=128,
                    scroll_layers=("fn", "scroll"), slow_layers=("system", "aim")),
    outline=((-17.0, -20.0), (22.0, -20.0), (22.0, 20.0), (-17.0, 20.0)),
    items=(replace(parts.MODULE_CABLE, count=2),        # one is a spare: its stiff end gets creased
            parts.Item("34 mm ball, as in Logitech's M570, M575 and MX Ergo", maker="PERIPRO-303"),
           parts.Item("lens for the sensor, PixArt LM18-LSI"),
           parts.Item("2 mm ball of silicon nitride (Si3N4) or zirconia, for the bearings: they run lighter than printed ones", 3),
           parts.Item("M2 × 5 pan head screw", len(CARRIER.screws)), replace(parts.M2_INSERT, count=len(CARRIER.screws))),
)

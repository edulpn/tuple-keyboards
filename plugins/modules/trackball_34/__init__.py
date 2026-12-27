from dataclasses import replace
from pathlib import Path

from plugins.modules.trackball_34.board import CARRIER
from plugins.modules.trackball_34.body import BODY
from tuple_kb.core import cartridge, parts
from tuple_kb.core.firmware import Qmk, Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

PLUGIN = Plugin(
    id="trackball-34",
    kind=Kind.MODULE,
    title="34 mm trackball",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    needs=Needs(signals=(S.SCLK, S.MOSI, S.MISO, S.MODULE_CS, S.GPIO1, S.GPIO2), fast=(S.SCLK, S.MOSI, S.MISO),
                current_ma={"3V3": 5.0}),                       # an allowance: the sensor draws 0.6 mA while the ball moves
    parts={"module-connector": parts.PORT_CONNECTOR},
    carrier=CARRIER,
    body=BODY,
    cartridge=cartridge.load(Path(__file__).with_name("cartridge.toml")),
    outline=((-17.0, -20.0), (22.0, -20.0), (22.0, 20.0), (-17.0, 20.0)),
    items=(parts.MODULE_CABLE, parts.Item("34 mm ball, as in Logitech's M570, M575 and MX Ergo", maker="PERIPRO-303"),
           parts.Item("lens for the sensor, PixArt LM18-LSI"),
           parts.Item("2 mm ball of silicon nitride (Si3N4) or zirconia, if you want bearings that run lighter", 3),
           parts.Item("M2 × 5 pan head screw", len(CARRIER.screws)), replace(parts.M2_INSERT, count=len(CARRIER.screws))),
)

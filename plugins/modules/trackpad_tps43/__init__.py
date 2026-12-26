from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

W, H = 43.0, 40.0                   # mm, Azoteq's TPS43

PLUGIN = Plugin(
    id="trackpad-tps43",
    kind=Kind.MODULE,
    title="Azoteq TPS43 trackpad",
    firmware=frozenset({"qmk", "zmk"}),
    needs=Needs(signals=(S.SDA, S.SCL, S.GPIO1, S.GPIO2),       # GPIO 1 = RDY, GPIO 2 = reset
                current_ma={"3V3": 5.0}, i2c=(0x74,)),
    parts={"module-connector": parts.VIK_CONNECTOR},
    outline=((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)),
)

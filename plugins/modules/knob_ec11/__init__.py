from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

SIZE = 25.0                         # mm: the knob with room for fingers around it

PLUGIN = Plugin(
    id="knob-ec11",
    kind=Kind.MODULE,
    title="rotary knob with a push button (EC11)",
    firmware=frozenset({"qmk", "zmk"}),
    needs=Needs(signals=(S.GPIO1, S.GPIO2), current_ma={"3V3": 1.0}, button=True),     # A and B
    parts={"module-connector": parts.VIK_CONNECTOR, "module-button": parts.BUTTON_HEADER,
           "button-diode": parts.DIODE},
    outline=((-SIZE / 2, -SIZE / 2), (SIZE / 2, -SIZE / 2), (SIZE / 2, SIZE / 2), (-SIZE / 2, SIZE / 2)),
)

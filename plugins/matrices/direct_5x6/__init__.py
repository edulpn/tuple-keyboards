from tuple_kb.core import parts
from tuple_kb.core.firmware import Qmk, Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin, Provides
from tuple_kb.core.signals import Signal as S

PLUGIN = Plugin(
    id="direct-5x6",
    kind=Kind.MATRIX,
    title="5 rows by 6 columns, straight to the controller",
    firmware={"qmk": Qmk({"diode_direction": "COL2ROW"}), "zmk": Zmk()},
    needs=Needs(signals=(S.ROW0, S.ROW1, S.ROW2, S.ROW3, S.ROW4, S.COL0, S.COL1, S.COL2, S.COL3, S.COL4, S.COL5)),
    provides=Provides(matrix=(5, 6)),
    parts={"key-diodes": parts.DIODE},
)

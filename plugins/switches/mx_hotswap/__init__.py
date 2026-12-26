from tuple_kb.core import parts
from tuple_kb.core.firmware import Qmk, Zmk
from tuple_kb.core.plugin import Kind, Plugin, Provides

PLUGIN = Plugin(
    id="mx-hotswap",
    kind=Kind.SWITCH,
    title="MX switches in hotswap sockets",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    provides=Provides(pitch=(19.05, 19.05)),
    parts={"key-switches": parts.MX_SOCKET},
    items=(parts.Item("MX switch", per="key"),),
)

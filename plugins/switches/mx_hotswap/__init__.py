from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind, Plugin, Provides

PLUGIN = Plugin(
    id="mx-hotswap",
    kind=Kind.SWITCH,
    title="MX switches in hotswap sockets",
    firmware=frozenset({"qmk", "zmk"}),
    provides=Provides(pitch=(19.05, 19.05)),
    parts={"key-switches": parts.MX_SOCKET},
)

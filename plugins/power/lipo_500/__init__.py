from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind, Needs, Plugin, Provides

PLUGIN = Plugin(
    id="lipo-500",
    kind=Kind.POWER,
    title="one 500 mAh lithium battery per half",
    firmware=frozenset({"zmk"}),
    needs=Needs(features=frozenset({"charger"})),
    provides=Provides(features=frozenset({"battery"})),
    parts={"battery-socket": parts.BATTERY_SOCKET, "battery-switch": parts.SLIDE_SWITCH},
)

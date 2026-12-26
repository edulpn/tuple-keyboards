from tuple_kb.core import parts
from tuple_kb.core.firmware import Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin, Provides

PLUGIN = Plugin(
    id="lipo-500",
    kind=Kind.POWER,
    title="one 500 mAh lithium battery per half",
    firmware={"zmk": Zmk({
        "CONFIG_ZMK_SLEEP": "y",                                        # deep sleep after 15 minutes; any key wakes it
    }, main={
        "CONFIG_ZMK_SPLIT_BLE_CENTRAL_BATTERY_LEVEL_FETCHING": "y",     # the computer sees both batteries
        "CONFIG_ZMK_SPLIT_BLE_CENTRAL_BATTERY_LEVEL_PROXY": "y",
    })},
    needs=Needs(features=frozenset({"charger"})),
    provides=Provides(features=frozenset({"battery"})),
    parts={"battery-socket": parts.BATTERY_SOCKET, "battery-switch": parts.SLIDE_SWITCH},
)

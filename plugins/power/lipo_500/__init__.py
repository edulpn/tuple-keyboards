from tuple_kb.core import parts
from tuple_kb.core.firmware import Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin, Provides

PLUGIN = Plugin(
    id="lipo-500",
    kind=Kind.POWER,
    title="one 500 mAh lithium battery per half",
    firmware={"zmk": Zmk({
        "CONFIG_ZMK_SLEEP": "y",                                        # deep sleep, which only a key ends and not the pointer.
        "CONFIG_ZMK_IDLE_SLEEP_TIMEOUT": "7200000",                     # So not before 2 hours: longer than a film or a meeting
    }, main={
        "CONFIG_ZMK_SPLIT_BLE_CENTRAL_BATTERY_LEVEL_FETCHING": "y",     # the computer sees both batteries
        "CONFIG_ZMK_SPLIT_BLE_CENTRAL_BATTERY_LEVEL_PROXY": "y",
    })},
    needs=Needs(features=frozenset({"charger"})),
    provides=Provides(features=frozenset({"battery"})),
    parts={"battery-socket": parts.BATTERY_SOCKET, "battery-switch": parts.SLIDE_SWITCH},
    items=(parts.Item("lithium cell, 3.7 V, 500 mAh, with protection and a JST PH plug, 5.5 × 30 × 35 mm at most (503035), "
                      "wires of 80 mm or more"),
           parts.Item("double-sided foam tape, 1 mm thick, 10 × 30 mm", 2)),
)

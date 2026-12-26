from tuple_kb.core.firmware import Zmk
from tuple_kb.core.plugin import Kind, Needs, Plugin

PLUGIN = Plugin(
    id="ble",
    kind=Kind.LINK,
    title="Bluetooth, no cable",
    firmware={"zmk": Zmk()},
    needs=Needs(features=frozenset({"ble", "battery"})),
)

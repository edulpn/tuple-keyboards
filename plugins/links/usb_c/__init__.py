from tuple_kb.core import parts
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

PLUGIN = Plugin(
    id="usb-c",
    kind=Kind.LINK,
    title="a USB-C cable: 5 V, ground, TX and RX",
    firmware=frozenset({"qmk"}),
    needs=Needs(signals=(S.LINK_TX, S.LINK_RX, S.HAND), current_ma={"5V": 0.0}),    # it carries the rail, and draws nothing
    parts={"link-jack": parts.USB_C_JACK, "link-resistor-tx": parts.LINK_RESISTOR, "link-resistor-rx": parts.LINK_RESISTOR,
           "link-capacitor-tx": parts.LINK_CAPACITOR, "link-capacitor-rx": parts.LINK_CAPACITOR, "link-fuse": parts.FUSE},
)

from tuple_kb.core import parts, values
from tuple_kb.core.firmware import Qmk
from tuple_kb.core.plugin import Kind, Needs, Plugin
from tuple_kb.core.signals import Signal as S

PLUGIN = Plugin(
    id="usb-c",
    kind=Kind.LINK,
    title="a USB-C cable: 5 V, ground, TX and RX",
    firmware={"qmk": Qmk(
        {"split": {"enabled": True, "transport": {"protocol": "serial", "watchdog": True}, "usb_detect": {"enabled": True}}},
        defines={"SERIAL_USART_FULL_DUPLEX": "", "SERIAL_USART_TX_PIN": "$link_tx", "SERIAL_USART_RX_PIN": "$link_rx",
                 "SERIAL_USART_SPEED": str(values.LINK_BAUD)},
        code="""
// The RHS jumper joins this pin to ground on the right half. QMK's own function reads it without a pull-up, so the left half's
// pin would be loose: this one takes its place.
bool is_keyboard_left_impl(void) {
    gpio_set_pin_input_high($hand);
    wait_us(100);
    return gpio_read_pin($hand);
}
""")},
    needs=Needs(signals=(S.LINK_TX, S.LINK_RX, S.HAND), current_ma={"5V": 0.0}),    # it carries the rail, and draws nothing
    parts={"link-jack": parts.USB_C_JACK, "link-resistor-tx": parts.LINK_RESISTOR, "link-resistor-rx": parts.LINK_RESISTOR,
           "link-capacitor-tx": parts.LINK_CAPACITOR, "link-capacitor-rx": parts.LINK_CAPACITOR, "link-fuse": parts.FUSE,
           "link-surge-tx": parts.LINK_SURGE, "link-surge-rx": parts.LINK_SURGE},
    items=(parts.Item("USB-C cable with data lines, 2 m at most, to join the halves", per="keyboard"),),
)

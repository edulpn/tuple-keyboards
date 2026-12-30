from tuple_kb.core import adapter, parts
from tuple_kb.core.firmware import Qmk, Screen, Zmk
from tuple_kb.core.plugin import Body, Kind, Needs, Plugin
from tuple_kb.core.schematic import RAW
from tuple_kb.core.solids import Prism, rectangle

W, H, THICK = 35.6, 33.7, 2.9       # mm, the screen's own board at its largest, and with its glass
SEEN = (31.0, 16.6)                 # the window: 29.42 x 14.7 mm of it lights up
SEEN_AT = (0.0, 1.0)

# The screen is stuck into a pocket of the lid by the dark border of its glass, and the adapter hangs behind it on foam tape
LID, OVER, TAPE = 2.0, 1.0, 1.5
BOARD = -OVER - THICK - TAPE
BODY = Body(
    lid_cut=(Prism(rectangle((W + 0.4, H + 0.4), 0.5), -LID - 1, -OVER),
             Prism(rectangle(SEEN, 1.0, SEEN_AT), -OVER - 1, -0.6),
             Prism(rectangle(SEEN, 1.0, SEEN_AT), -0.6, 0.01, top=rectangle((SEEN[0] + 1.2, SEEN[1] + 1.2), 1.0, SEEN_AT))),
    board=BOARD,
    fills=(Prism(rectangle((W, H)), -OVER - THICK, -OVER),),
    glass=(Prism(rectangle(SEEN, 1.0, SEEN_AT), -OVER, -OVER + 0.1),),
)

PLUGIN = Plugin(
    id="screen-13",
    kind=Kind.MODULE,
    title="Screen (1.3 inch OLED)",
    firmware={"qmk": Qmk(), "zmk": Zmk()},
    screen=Screen(128, 64),
    needs=Needs(signals=adapter.SIGNALS, current_ma={"3V3": 40.0, RAW: 0.0}, i2c=(0x3C,)),
    parts=parts.FOR_A_MODULE,
    carrier=adapter.CARRIER,
    body=BODY,
    outline=((-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)),
    items=(parts.MODULE_CABLE, parts.Item("1.3 inch OLED screen on its board, 128 × 64, SH1106 or SSD1306, I2C, 35.6 × 33.7 mm at most"),
           parts.Item("thin insulated wire, 30 mm", 4), parts.Item("double-sided foam tape, 1.5 mm thick, 15 × 20 mm"),
           parts.Item("thin double-sided tape, 2 × 30 mm", 2)),
)

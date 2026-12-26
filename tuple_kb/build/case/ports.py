"""The openings to the outside. They all cross the seam, so neither the tub nor the frame has to be printed over a gap.

The same on both halves: the parts are always on the upper face, and a controller's USB port sits in the middle of its
thickness, so turning it over hardly moves the port."""
from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.outlines import outer
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import Tunnel

INWARDS = 3.0                                   # how far an opening reaches in over the board


def tunnels(design: Design) -> dict[str, Tunnel]:
    """Every port a keyboard's builds use: the case is the same for all of them."""
    keyboard, (_, _, x1, y1) = design.keyboard, outer(design).bounds
    controller, jack, switch = keyboard.controller, keyboard.places["link-jack"], keyboard.places["battery-switch"]
    wide, tall = (size + 2 * s.PLUG_GAP for size in s.PLUG)
    usb_x, usb_z = (controller.x0 + controller.x1) / 2, s.HEADER + s.CONTROLLER / 4
    thumb = (10.0, 7.0)
    return {
        "usb": Tunnel((usb_x, controller.y1 - 0.5, usb_z), (usb_x, y1 + 1, usb_z), (wide, tall + s.CONTROLLER / 2)),
        "link": Tunnel((x1 - INWARDS - s.BOARD_IN - s.FLOAT - s.WALL, jack.y, s.JACK_UP), (x1 + 1, jack.y, s.JACK_UP), (wide, tall)),
        "battery switch": Tunnel((switch.x, switch.y + 2.35, s.LEVER_UP), (switch.x, y1, s.LEVER_UP),
                                 (s.LEVER + s.LEVER_TRAVEL + 1.5, s.LEVER + 2.0), end=thumb),
    }

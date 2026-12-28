"""Where the screws go that hold the frame on the tub."""
from shapely.geometry import LineString, Point

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.outlines import frame_screws
from tuple_kb.build.case.ports import tunnels
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY


def screws(design: Design) -> list[XY]:
    """The frame's: clear of the ports and of the lid's screws."""
    ways = [LineString([port.start[:2], port.stop[:2]]).buffer(max(port.size[0], (port.end or port.size)[0]) / 2, cap_style="flat")
            for port in tunnels(design).values()]
    return frame_screws(design, [*ways, *(Point(screw.at).buffer(s.LID_TAB) for screw in design.keyboard.case.lid_screws)])

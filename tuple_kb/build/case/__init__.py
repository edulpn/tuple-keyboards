"""The case of one half: tub, plate, frame and lid. Drawn for the lhs; the rhs is printed as the mirror image.

From the desk up: the tub's floor with the battery, the half board hanging from the plate, the plate's thin edge floating between
foam pads on the tub's ledge and under the frame, the frame, screwed on from below, and the lid, screwed on from above.
"""
from shapely.geometry import LineString, Point

from tuple_kb.build.case.frame import frame
from tuple_kb.build.case.lid import lid
from tuple_kb.build.case.outlines import frame_screws, tent
from tuple_kb.build.case.plate import plate
from tuple_kb.build.case.ports import tunnels
from tuple_kb.build.case.tub import tub
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Solid

__all__ = ["parts", "screws", "tent"]


def screws(design: Design) -> list[XY]:
    """The frame's: clear of the ports and of the lid's screws."""
    ways = [LineString([port.start[:2], port.stop[:2]]).buffer(max(port.size[0], (port.end or port.size)[0]) / 2, cap_style="flat")
            for port in tunnels(design).values()]
    return frame_screws(design, [*ways, *(Point(at).buffer(2.6) for at in design.keyboard.case.lid_screws)])


def parts(design: Design, side: str) -> dict[str, Solid]:
    at, ports = screws(design), list(tunnels(design).values())
    return {solid.name: solid for solid in (tub(design, at, ports), plate(design, at), frame(design, at, ports), lid(design, side))}

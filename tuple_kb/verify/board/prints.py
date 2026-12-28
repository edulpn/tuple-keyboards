"""What is printed on the board has to lead a builder to the right part, on the face that is up as well as the one below."""
from collections.abc import Iterator, Mapping

from shapely.geometry import Point

from tuple_kb.core import schematic
from tuple_kb.core import values as v
from tuple_kb.core.board import FACES, Board, Placed
from tuple_kb.core.check import Check
from tuple_kb.core.signals import Jumper

BESIDE, NEARER = 1.0, 0.5               # mm: a label's distance from its part, and how much further the next part has to be
PINS = 2.0                              # mm between the battery socket's pins

MEASURED = {"RAW": 1, "GND": 2, "VCC": 1, "D0": 1, "D1": 1}     # the controller's holes that the build guide measures: how many are named

LABELS: Mapping[str, str] = {
    **{schematic.jumper_place(jumper): jumper.removeprefix("LED ").upper() for jumper in Jumper},
    "link-resistor-tx": f"{v.LINK_OHMS:.0f}", "link-resistor-rx": f"{v.LINK_OHMS:.0f}", "led-resistor": f"{v.LED_DATA_OHMS:.0f}",
    "link-capacitor-tx": f"{v.LINK_CAPACITOR * 1e12:.0f}p", "link-capacitor-rx": f"{v.LINK_CAPACITOR * 1e12:.0f}p",
    "led-buffer-capacitor": f"{v.LED_CAPACITOR * 1e9:.0f}n", "link-fuse": "FUSE", "module-fuse": "FUSE",
    "link-surge-tx": "TVS", "link-surge-rx": "TVS", "reset-button": "RESET",
}


def checks(board: Board) -> Iterator[Check]:
    parts = {part.ref: part for part in board.parts}
    faults = [fault for face in FACES for place, label in LABELS.items() for fault in _label(board, parts, face, place, label)]
    yield Check("labels beside their own parts", not faults, "; ".join(faults[:3]) or f"{len(LABELS)} parts on both faces")
    faults = [fault for face in FACES for fault in battery_marks(board, parts["battery-socket"], face)]
    yield Check("+ and - at the battery's holes", not faults, "; ".join(faults) or "right on both faces")
    faults = [fault for face in FACES for fault in switch_marks(board, parts["battery-switch"], face)]
    yield Check("ON at the battery switch", not faults, "; ".join(faults) or "right on both faces")
    faults = [fault for face in FACES for fault in hole_names(board, parts["controller"], face)]
    yield Check("names at the holes to measure", not faults, "; ".join(faults[:3]) or f"{sum(MEASURED.values())} on both faces")


def hole_names(board: Board, controller: Placed, face: str) -> Iterator[str]:
    """Each name's nearest hole has to be one of that name, clearly nearer than any other."""
    for name, count in MEASURED.items():
        found = [text for text in board.texts if text.face == face and text.text == name]
        if len(found) != count:
            yield f"{len(found)} {name} on face {face}"
        for text in found:
            away = sorted((Point(controller.point(pad.at)).distance(text.shape()), pad.name) for pad in controller.footprint.pads)
            other = next(distance for distance, pad in away if pad != name)
            if away[0][1] != name or other < away[0][0] + NEARER:
                yield f"{name} on face {face} could be {next(pad for _, pad in away if pad != name)}'s"


def _label(board: Board, parts: Mapping[str, Placed], face: str, place: str, label: str) -> Iterator[str]:
    """The controller is left out: it covers what is near it, and nobody takes it for a resistor."""
    def away(text, part: Placed) -> float:
        return min((text.shape().distance(body) for side in ("up", "down") for body in part.bodies(side)), default=99.0)
    near = [text for text in board.texts if text.face == face and text.text == label and away(text, parts[place]) <= BESIDE]
    if not near:
        yield f"no {label} beside {place} on face {face}"
        return
    text = min(near, key=lambda t: away(t, parts[place]))
    others = {ref: away(text, part) for ref, part in parts.items() if ref not in (place, "controller")}
    closest = min(others, key=others.get)
    if others[closest] < away(text, parts[place]) + NEARER:
        yield f"{label} on face {face} could be {closest}'s"


def switch_marks(board: Board, switch: Placed, face: str) -> Iterator[str]:
    """The lever joins the common contact to the end it points to (C&K's data sheet), so ON goes beside the controller's end."""
    found = [text for text in board.texts if text.face == face and text.text == "ON"]
    if len(found) != 1:
        yield f"{len(found)} ON on face {face}"
        return
    nearest = min(switch.footprint.pads, key=lambda pad: Point(switch.point(pad.at)).distance(Point(found[0].at)))
    if switch.nets.get(nearest.name) != schematic.RAW:
        yield f"ON on face {face} is at {switch.nets.get(nearest.name)}"
    if any(found[0].shape().intersects(body) for body in switch.bodies("up")):
        yield f"the switch hides ON on face {face}"


def battery_marks(board: Board, socket: Placed, face: str) -> Iterator[str]:
    """The holes nearest to the + and the - printed on a face, a socket's width apart, meet the battery's two sides."""
    holes = {}
    for sign, net in (("+", "BATTERY"), ("-", schematic.GND)):
        found = [text for text in board.texts if text.face == face and text.text == sign]
        if len(found) != 1:
            yield f"{len(found)} {sign} on face {face}"
            return
        pads = [(Point(socket.point(pad.at)), pad) for pad in socket.footprint.pads]
        holes[sign], pad = min(pads, key=lambda p: p[0].distance(Point(found[0].at)))
        if socket.nets.get(pad.name) != net:
            yield f"{sign} on face {face} is at {socket.nets.get(pad.name)}"
        if any(found[0].shape().intersects(body) for side in ("up", "down") for body in socket.bodies(side)):
            yield f"the socket hides {sign} on face {face}"
    if abs(holes["+"].distance(holes["-"]) - PINS) > 0.01:
        yield f"+ and - on face {face} are {holes['+'].distance(holes['-']):.1f} mm apart"

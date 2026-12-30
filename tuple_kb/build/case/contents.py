"""What goes into the case, as plain blocks: the half board with its parts, the module, the battery, the keycaps, and what gets at them
from outside."""
from dataclasses import replace

from shapely import affinity
from shapely.geometry import box

from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.lid import in_bay
from tuple_kb.build.case.outlines import outer, tent
from tuple_kb.build.case.screws import screws as frame_screws
from tuple_kb.build.half_board import lay_out
from tuple_kb.build.module_board import lay_out as lay_out_module
from tuple_kb.core.geometry import key_centre
from tuple_kb.core.parts import RESET_BUTTON
from tuple_kb.core.resolver import Design
from tuple_kb.core.solids import XY, Cylinder, Prism, Shape, Solid, Step, Tunnel, cone, rectangle

KEYCAP, CAP_PRESSED, CAP_TOP = 18.2, 2.5, 13.0      # its width, and its lowest edge and its top above the plate
SWITCH = 13.9                                       # an MX switch, where it goes through the plate
M3, M3_HEAD, M3_LONG = 1.5, 2.95, 12.0              # countersunk screws: radii of the thread and the head, and the length with the head
M2, M2_HEAD, M2_LONG, M2_PAN_LONG = 1.0, 1.9, 6.0, 5.0      # the pan head ones are measured without it
# what comes in from outside, up from the half board's top, or a mistake in sizes.py would move it along with its opening
PLUG = 12.35, 6.5                                   # the largest USB-C plug's body that USB-IF allows
USB_UP = 2.5, 4.1                                   # the middle of a controller's port, with its components down and up: the port is 3.2 mm
                                                    # high and sunk into a board of 1.6 mm, which is 2.5 mm up on its headers
JACK_UP, LEVER_UP, LEVER = 1.88, 2.5, (3.5, 1.5)    # by GCT's and C&K's drawings; the lever's width with its way, and its height
FINGERTIP, FINGER_IN, FINGER_UP = (11.0, 7.0), 1.5, 1.0     # with its nail towards the lever: how far it comes in, and its middle
CLIP = 0.5                                          # a paper clip's radius
BATTERY = 1.0 + 5.5 + 0.5                           # foam tape, the cell, and what it may swell by


def of(design: Design, side: str) -> list[Solid]:
    """All of it. The battery and what comes in from outside are there on every build, as the case is the same for all."""
    return [half_board(design, side), switches(design), keycaps(design), battery(design), *screws(design),
            *modules(design, side), *from_outside(design)]


def half_board(design: Design, side: str) -> Solid:
    """With every part this half has, except the switches, and the screws that hold it to the plate."""
    board, fitted = lay_out(design), design.halves[side].parts
    shapes: list[Shape] = [Prism(board.whole(), -s.BOARD, 0)]
    shapes += [part for at in design.keyboard.screws for part in _pan_head(at, -s.BOARD)]
    for part in board.parts:
        kind = fitted.get(part.ref) or fitted.get(part.ref.rsplit("-", 1)[0])
        if kind:
            up = [] if part.ref.startswith("key-switches") else part.bodies("up")
            shapes += [Prism(body, 0, kind.height) for body in up]
            shapes += [Prism(body, -s.BOARD - kind.height, -s.BOARD) for body in part.bodies("down")]
    if any(module.carrier and not (module.body and module.body.cable) for module in design.halves[side].modules.values()):
        shapes.append(_cable(design))
    return _solid(design, "half board", shapes)


def _cable(design: Design) -> Prism:
    """The module's, on the board from one connector to past the other, where it turns back."""
    connector = next(part for part in lay_out(design).parts if part.ref == "module-connector")
    x, bay = connector.bodies("up")[0].bounds[2], next(iter(design.keyboard.bays.values())).box
    return Prism(box(x + 0.1, connector.at[1] - s.CABLE[0] / 2, bay.x1 - 2, connector.at[1] + s.CABLE[0] / 2), 0, s.CABLE[1])


def _pan_head(at: XY, under: float) -> tuple[Shape, ...]:
    """An M2 screw that comes from below, through a board whose lower face is there."""
    return Cylinder(at, s.SMALL_HEAD[0], under - s.SMALL_HEAD[1], under), Cylinder(at, M2, under, under + M2_PAN_LONG)


def switches(design: Design) -> Solid:
    """As far as they are in the plate."""
    turned = [(affinity.rotate(rectangle((SWITCH, SWITCH)), key.rot, origin=(0, 0)), key_centre(key, design.pitch))
              for key in design.keyboard.keys]
    return _solid(design, "switches", [Prism(affinity.translate(shape, *at), 0, s.PLATE) for shape, at in turned])


def screws(design: Design) -> list[Solid]:
    """The frame's and the lid's, as deep as their heads sink in."""
    low, high = s.HEAD_TOP - (M3_HEAD - s.SCREW), s.TOP - (s.LID_HEAD - M2_HEAD)
    frame = [part for at in frame_screws(design) for part in (
        Cylinder(at, M3, low, low + M3_LONG), cone(at, M3_HEAD, low, M3, low + M3_HEAD - M3))]
    lid = [part for screw in design.keyboard.case.lid_screws for part in (
        Cylinder(screw.at, M2, high - M2_LONG, high), cone(screw.at, M2, high - M2_HEAD + M2, M2_HEAD, high))]
    return [_solid(design, "frame's screws", frame), _solid(design, "lid's screws", lid)]


def keycaps(design: Design) -> Solid:
    """Pressed and not, in one."""
    shapes = []
    for key in design.keyboard.keys:
        wide, deep = (size * pitch - (pitch - KEYCAP) for size, pitch in zip((key.w, key.h), design.pitch, strict=True))
        cap = affinity.rotate(rectangle((wide, deep)), key.rot, origin=(0, 0))
        shapes.append(Prism(affinity.translate(cap, *key_centre(key, design.pitch)), s.PLATE + CAP_PRESSED, s.PLATE + CAP_TOP))
    return _solid(design, "keycaps", shapes)


def modules(design: Design, side: str) -> list[Solid]:
    out = []
    for module in design.halves[side].modules.values():
        if not module.body or not module.carrier:
            continue
        if module.body.cable:
            out.append(_solid(design, "cable", [in_bay(design, side, shape) for shape in module.body.cable]))
        board, top = lay_out_module(module), module.body.board
        shapes = [*module.body.fills, Prism(board.outline, top - s.BOARD, top),
                  *(part for at in module.carrier.screws for part in _pan_head(at, top - s.BOARD))]
        for part in board.parts:
            tall = module.carrier.parts[part.ref].part.height
            shapes += [Prism(body, top - s.BOARD - tall, top - s.BOARD) for body in part.bodies("down")]
            shapes += [Prism(body, top, top + tall) for body in part.bodies("up")]
        out.append(_solid(design, module.id, [in_bay(design, side, shape) for shape in shapes]))
        out += [Solid(f"{module.id}-{name}", tuple(replace(step, shapes=tuple(in_bay(design, side, shape) for shape in step.shapes))
                                                   for step in part.steps), tent(design))
                for name, part in module.body.prints.items() if part.fitted]
    return out


def battery(design: Design) -> Solid:
    x, y = design.keyboard.case.battery
    cell = box(x - 15, y - 17.5, x + 15, y + 17.5)
    below = Prism(cell.buffer(1), -s.DEEP - 1, 0, floor=s.FLOOR)
    return _solid(design, "battery", [Prism(cell, -s.DEEP, 0, floor=s.FLOOR + BATTERY)]).cut(below)


def from_outside(design: Design) -> list[Solid]:
    """What has to get at the parts on the board: the largest plugs, as far in as they go, the switch's lever and the finger that slides it,
    and a paper clip."""
    parts = {part.ref: part for part in lay_out(design).parts}
    controller, jack, switch = (parts[ref].bodies("up")[0].bounds for ref in ("controller", "link-jack", "battery-switch"))
    usb, link, lever = (controller[0] + controller[2]) / 2, parts["link-jack"].at[1], (switch[0] + switch[2]) / 2
    wide, high = PLUG
    back = outer(design).bounds[3]
    low, top = USB_UP
    middle, port = (low + top) / 2, controller[3] + 0.5
    ways = {
        "usb plug": Tunnel((usb, port, middle), (usb, port + 40, middle), (wide, high + top - low)),
        "link plug": Tunnel((jack[2], link, JACK_UP), (jack[2] + 40, link, JACK_UP), PLUG),
        "switch's lever": Tunnel((lever, switch[3] + 0.05, LEVER_UP), (lever, back - FINGER_IN - 1, LEVER_UP), LEVER, corner=0.1),
        "fingertip": Tunnel((lever, back - FINGER_IN, FINGER_UP), (lever, back + 20, FINGER_UP), FINGERTIP, corner=3.0),
        "paper clip": Cylinder(parts["reset-button"].at, CLIP, -s.DEEP, -s.BOARD - RESET_BUTTON.height - 0.05),
    }
    return [_solid(design, name, [replace(way, corner=2.0) if name in ("usb plug", "link plug") else way]) for name, way in ways.items()]


def _solid(design: Design, name: str, shapes: list[Shape]) -> Solid:
    return Solid(name, (Step("add", tuple(shapes)),), tent(design))

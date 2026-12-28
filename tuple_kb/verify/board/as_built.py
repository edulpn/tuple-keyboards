"""Each half as it is built: every part at its place, the right way up, and what its contacts then touch.

KiCad's rule check already shows that all copper of one net is joined and no two nets touch. So a contact's net is that of
the pad under it, and a part's contacts have to meet the nets that the circuit needs. The rhs is the board turned over.
"""
from collections.abc import Iterator, Mapping

from shapely.geometry import Point

from tuple_kb.build.half_board import lay_out
from tuple_kb.core import schematic
from tuple_kb.core.board import Board, Placed
from tuple_kb.core.check import Check
from tuple_kb.core.resolver import Design
from tuple_kb.core.signals import SOCKET, Signal
from tuple_kb.verify.board.contacts import BATTERY_HOLE, FITTED, Fitted
from tuple_kb.verify.board.prints import battery_marks

UP = {"lhs": "F", "rhs": "B"}           # the face that is up
DOWN = {"lhs": "B", "rhs": "F"}
Touches = Mapping[str, frozenset[str]]                          # contact: the nets it touches


def checks(design: Design) -> Iterator[Check]:
    board = lay_out(design)
    for side in design.halves:
        yield from half(design, board, side)
    if "link-jack" in design.halves["lhs"].parts:
        yield from link(board)


def touches(part: Placed, fitted: Fitted, side: str) -> Touches:
    """What each contact of a part meets on this half. Upside down, left and right change places."""
    out: dict[str, set[str]] = {}
    turned = {"up": side == "rhs", "down": side == "lhs", "holes": False}[fitted.side]
    face = "B" if turned else "F"
    for contact, (x, y) in fitted.contacts:
        at = Point(-x if turned else x, y)
        nets = {str(part.nets.get(pad.name, "nothing")) for pad in part.footprint.pads
                if (pad.takes(at, fitted.hole) if fitted.through else pad.faces == face and pad.shape().buffer(0.01).contains(at))}
        out.setdefault(contact, set()).update(nets or {"no pad"})
    return {contact: frozenset(nets) for contact, nets in out.items()}


def half(design: Design, board: Board, side: str) -> Iterator[Check]:
    parts = {p.ref: p for p in board.parts}
    fitted = design.halves[side].parts
    keys = {f"{k.row}{k.col}": k for k in design.keyboard.keys}
    chain = {f"{design.keyboard.keys[index].row}{design.keyboard.keys[index].col}": n for n, index in enumerate(design.keyboard.led_order)}
    wrong: dict[str, list[str]] = {}

    def expect(what: str, place: str, part_id: str, nets: Mapping[str, str]) -> None:
        found = touches(parts[place], FITTED[part_id], side)
        for contact, net in nets.items():
            if found[contact] != {str(net)}:
                wrong[what].append(f"{place} {contact} meets {', '.join(sorted(found[contact]))}, not {net}")

    wrong["controller"] = []
    controller = fitted["controller"].id
    expect("controller", "controller", controller, _controller(controller))
    wrong["switches"] = []
    for name, key in keys.items():
        found = touches(parts[f"key-switches-{name}"], FITTED[fitted["key-switches"].id], side)
        wanted = {frozenset({str(schematic.col_net(key.col))}), frozenset({schematic.switch_net(key.row, key.col)})}
        if set(found.values()) != wanted:
            wrong["switches"].append(f"key {name} meets {sorted(map(sorted, found.values()))}")
    wrong["diodes"] = []
    for name, key in keys.items():
        expect("diodes", f"key-diodes-{name}", fitted["key-diodes"].id, {
            "A": schematic.switch_net(key.row, key.col), "K": schematic.row_net(key.row)})
    if "key-leds" in fitted:
        wrong["LEDs"] = []
        for name, number in chain.items():
            expect("LEDs", f"key-leds-{name}", fitted["key-leds"].id, {
                "VDD": "5V", "GND": "GND", "DIN": schematic.led_net(number, len(keys)), "DOUT": schematic.led_net(number + 1, len(keys))})
        wrong["LED buffer"] = []
        expect("LED buffer", "led-buffer", fitted["led-buffer"].id, {"A": Signal.LED_DATA, "GND": "GND", "Y": "LED-BUFFERED", "VCC": "5V"})
    wrong["module connector"] = []
    expect("module connector", "module-connector", fitted["module-connector"].id, {
        "3V3": "3V3", "GND": "GND", "RAW": "MODULE-RAW", "LED": "LED-END", "SDA": Signal.SDA, "SCL": Signal.SCL, "GPIO1": Signal.GPIO1,
        "GPIO2": Signal.GPIO2, "MOSI": Signal.MOSI, "MISO": Signal.MISO, "SCLK": Signal.SCLK, "CS": Signal.MODULE_CS,
        "COL1": Signal.COL1, "ROW0": Signal.ROW0, "ROW1": Signal.ROW1, "ROW2": Signal.ROW2, "ROW3": Signal.ROW3, "ROW4": Signal.ROW4})
    wrong["module port's fuse"] = []
    expect("module port's fuse", "module-fuse", fitted["module-fuse"].id, {"1": "RAW", "2": "MODULE-RAW"})
    wrong["reset button"] = []
    expect("reset button", "reset-button", fitted["reset-button"].id, {"a": "RST", "b": "GND"})
    if "link-jack" in fitted:
        wrong["link jack's supply"] = []
        expect("link jack's supply", "link-jack", fitted["link-jack"].id, {"5V": "LINK-5V", "GND": "GND"})
        wrong["link's surge protection"] = []
        for place, line in (("link-surge-tx", "LINK-D+"), ("link-surge-rx", "LINK-D-")):
            expect("link's surge protection", place, fitted[place].id, {"1": line, "2": "GND"})
    if "battery-socket" in fitted:
        wrong["battery socket"] = list(battery_marks(board, parts["battery-socket"], DOWN[side]))     # it goes where the prints say
        wrong["battery socket"] += [f"{pad.name} has a hole too narrow for its pin" for pad in parts["battery-socket"].footprint.pads
                                    if not pad.takes(Point(pad.at), BATTERY_HOLE)]
        wrong["battery switch"] = _switch(parts["battery-switch"], side)
        wrong["battery's reach"] = _battery_reaches(design, parts, side)
    yield _which_side(board, side)
    for what, problems in wrong.items():
        yield Check(f"{side}: {what}", not problems, "; ".join(problems[:3]) or "every contact meets its net")


def _which_side(board: Board, side: str) -> Check:
    """The board says on each face what this half has there, and never the opposite."""
    says = {(text.text, text.face) for text in board.texts if text.text.startswith(f"{side} →")}
    right = {(f"{side} → switches on this side", UP[side]), (f"{side} → sockets on this side", DOWN[side])}
    return Check(f"{side}: which face is up, as printed", says == right, "; ".join(f"{text}: face {face}" for text, face in sorted(says)))


def _controller(controller: str) -> Mapping[str, str]:
    """The pins as printed on the controller, and the signals that the firmware will expect there."""
    pins = {contact for contact, _ in FITTED[controller].contacts}
    nets = {"GND": "GND", "VCC": "3V3", "RAW": "RAW", "RST": "RST", "D8": str(Signal.LED_DATA)}
    nets |= {hole: str(signal) for signal, (holes, _) in SOCKET.items() for hole in holes if hole != "D8"}
    return {pin: net for pin, net in nets.items() if pin in pins}


def _battery_reaches(design: Design, parts: Mapping[str, Placed], side: str) -> list[str]:
    """With its switch on, the battery feeds the controller and the module port, and nothing else that is fitted."""
    live = {"BATTERY", schematic.RAW}
    for jumper, closed in design.halves[side].jumpers.items():
        nets = {str(net) for net in schematic.JUMPERS[jumper].values()}
        if closed and nets & live:
            live |= nets
    places = set(design.halves[side].parts) - {"controller", "battery-socket", "battery-switch", "module-fuse", "module-connector"}
    return [f"it reaches {ref}" for ref, part in parts.items()
            if any(ref == place or ref.startswith(f"{place}-") for place in places) and live & {str(net) for net in part.nets.values()}]


def _switch(switch: Placed, side: str) -> list[str]:
    """One position joins the battery to RAW, the other leaves it open."""
    found = touches(switch, FITTED["slide-switch"], side)
    ends = {found["end"], found["other end"]}
    good = found["common"] == {"BATTERY"} and ends == {frozenset({"RAW"}), frozenset({"nothing"})}
    return [] if good else [f"it meets {found}"]


def link(board: Board) -> Iterator[Check]:
    """A straight cable joins equal contacts of the two jacks. Behind them each data line goes through its resistor."""
    parts = {p.ref: p for p in board.parts}
    behind = {parts[f"link-resistor-{line}"].nets["1"]: line for line in ("tx", "rx")}
    ends = {side: touches(parts["link-jack"], FITTED["usb-c-jack"], side) for side in ("lhs", "rhs")}
    for contact in ("D+", "D-"):
        meets = [sorted(behind.get(net, net) for net in ends[side][contact]) for side in ("lhs", "rhs")]
        yield Check(f"link cable: {contact}", sorted(meets) == [["rx"], ["tx"]],
                    f"joins {meets[0][0]} of the lhs to {meets[1][0]} of the rhs")

"""What the module port asks of the boards on both ends of its cable, docs/port.md, written down apart from what draws them."""
import math
from collections.abc import Iterator

from tuple_kb.core.board import Board, Placed
from tuple_kb.core.check import Check
from tuple_kb.core.schematic import GND, MODULE_RAW, RAW, V33
from tuple_kb.core.signals import Signal as S

# contacts 1 to 22 of a half board's connector, with the cable coming from below. A module's has them the other way round
LEDS = "LED data"
HALF = (None, S.COL1, S.ROW3, S.ROW2, S.ROW4, S.SDA, S.SCL, LEDS, V33, GND, RAW, RAW, GND, V33, S.ROW0, S.ROW1, S.GPIO1, S.MOSI, S.GPIO2,
        S.MODULE_CS, S.MISO, S.SCLK)
SUPPLIES = {V33, GND, RAW}
PITCH = 0.5                                     # mm
# the cable, mm: its length, what of that is stiff at each end, how far from a board it leaves a connector, and what has to be left over.
# Its ends lie about under the connector's origin
CABLE, STIFF, OVER, SLACK = 50.0, 8.0, 0.75, 1.0


def half(board: Board, connector: Placed) -> Iterator[Check]:
    faces = {face: _nets(connector, face, len(HALF)) for face in "FB"}
    for face, nets in faces.items():
        yield _contacts(face, nets, HALF, everything=True)
    # a cable the wrong way round joins the first contact to the last one of the half's own order
    harm = {f"{here} to {there}" for nets in faces.values() for here, there in zip(nets, nets[::-1], strict=True)
            if here != there and SUPPLIES & {here, there}}
    fuses = [part.nets for part in board.parts if part.ref == "module-fuse"]
    fused = fuses == [{"1": RAW, "2": MODULE_RAW}] and connector.nets.get("RAW") == MODULE_RAW
    yield Check("port: RAW goes through a fuse before the cable", fused, "on the half board")
    yield Check("port: a reversed cable joins no supply to anything else", not harm, ", ".join(sorted(harm)) or f"{len(HALF)} contacts")


def module(board: Board, connector: Placed, i2c: bool) -> Iterator[Check]:
    face = "F" if connector.footprint.bodies[0][1] == "up" else "B"
    nets = _nets(connector, face, len(HALF))
    yield _contacts(face, nets, HALF[::-1], everything=False)
    used = set(nets) & {S.SDA, S.SCL} if i2c else set()         # without an address of its own they are plain lines
    pulled = {net for part in board.parts if part.ref.startswith("pull-up") and V33 in part.nets.values() for net in part.nets.values()}
    yield Check("port: pull-ups for I2C, if it uses that", used <= pulled, ", ".join(sorted(used & pulled)) or "it doesn't use it")


def cable(half: float, module: float, room: float) -> Check:
    """For a module above the half board: straight on past both stiff ends, round, and back. The connectors are at `half` and `module`
    from the bay's middle, and there is `room` between the boards."""
    needs = (module + STIFF - half) + STIFF + math.pi / 2 * (room - 2 * OVER)
    return Check(f"port: the {CABLE:g} mm cable is long enough", needs + SLACK <= CABLE, f"{needs:.1f} mm, turning after its stiff end")


def _nets(connector: Placed, face: str, count: int) -> list[str | None]:
    """The net on each contact from 1 on, looked at from the connector's own face, with its cable coming from below."""
    side = 1 if face == "F" else -1
    found: list[str | None] = ["no contact"] * count
    for pad in connector.footprint.pads:
        number = (side * pad.at[0]) / PITCH + (count - 1) / 2
        if face in pad.faces and pad.name and pad.at[1] > 0 and abs(number - round(number)) < 0.01 and 0 <= round(number) < count:
            net = connector.nets.get(pad.name)
            found[round(number)] = {"LED-END": LEDS, S.LED_DATA: LEDS, MODULE_RAW: RAW}.get(net, net)
    return found


def _contacts(face: str, nets: list[str | None], order: tuple[str | None, ...], everything: bool) -> Check:
    wrong = [f"contact {number}: {here}, not {net}" for number, (here, net) in enumerate(zip(nets, order, strict=True), 1)
             if here != net and (everything or here is not None)]
    return Check(f"port: the connector's contacts on face {face}", not wrong, "; ".join(wrong) or "in its order")

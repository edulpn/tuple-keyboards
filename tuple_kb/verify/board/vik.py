"""What VIK, the module connector's standard, asks of a board (github.com/sadekbaroudi/vik), written down apart from what draws them.

What it only recommends, and how far each board follows that, is in docs/vik.md.
"""
from collections.abc import Iterator

from shapely.geometry import Polygon

from tuple_kb.core.board import Board, Placed
from tuple_kb.core.check import Check
from tuple_kb.core.schematic import GND, V33
from tuple_kb.core.signals import Signal

# contacts 1 to 12 of a keyboard's connector, with the cable coming from below. A module's has them the other way round
KEYBOARD = (V33, GND, Signal.SDA, Signal.SCL, "LED-END", "5V", Signal.GPIO1, Signal.MOSI, Signal.GPIO2, Signal.MODULE_CS, Signal.MISO,
            Signal.SCLK)
PITCH = 0.5                                     # mm
THINNEST = 0.15                                 # mm, the thinnest line that JLCPCB prints


def keyboard(board: Board, connector: Placed) -> Iterator[Check]:
    for face in "FB":
        yield _contacts(connector, face, KEYBOARD, everything=True)
    yield _logo(board, "FB", turned_over=True)


def module(board: Board, connector: Placed) -> Iterator[Check]:
    face = "F" if connector.footprint.bodies[0][1] == "up" else "B"
    yield _contacts(connector, face, KEYBOARD[::-1], everything=False)
    used = set(connector.nets.values()) & {Signal.SDA, Signal.SCL}
    pulled = {net for part in board.parts if part.ref.startswith("pull-up") and V33 in part.nets.values() for net in part.nets.values()}
    yield Check("VIK: pull-ups for I2C, if it uses that", used <= pulled, ", ".join(sorted(used & pulled)) or "it doesn't")
    yield _logo(board, "", turned_over=False)


def _contacts(connector: Placed, face: str, order: tuple[str, ...], everything: bool) -> Check:
    """Looked at from the connector's own face, with its cable coming from below."""
    side = 1 if face == "F" else -1
    pads = sorted((side * pad.at[0], pad.name, pad.at[1] > 0) for pad in connector.footprint.pads if face in pad.faces and pad.name)
    wrong = [] if len(pads) == len(order) else [f"{len(pads)} contacts"]
    for number, ((x, name, away), net) in enumerate(zip(pads, order, strict=False), 1):
        here = connector.nets.get(name)
        if not away or abs(x - (number - 6.5) * PITCH) > 0.01 or (here != net and (everything or here is not None)):
            wrong.append(f"contact {number}: {here}, not {net}")
    return Check(f"VIK: the connector's contacts on face {face}", not wrong, "; ".join(wrong) or "in its order")


def _beside(board: Board, face: str, turned_over: bool) -> Iterator[Polygon]:
    """What would cover a print on this face, or be covered by it. A board that serves turned over too has every part on either face."""
    for part in board.parts:
        for side in ("up", "down") if turned_over else ({"F": "up", "B": "down"}[face],):
            yield from part.bodies(side)
        yield from (part.move(pad.shape()) for pad in part.footprint.pads if face in pad.faces)
    yield from (text.shape() for text in board.texts if text.face == face)


def _logo(board: Board, faces: str, turned_over: bool) -> Check:
    logos = [drawing for drawing in board.drawings if drawing.name == "VIK"]
    missing = set(faces) - {logo.face for logo in logos} or (set() if logos else {"any face"})
    hidden = [logo for logo in logos if logo.width < THINNEST or not board.whole().contains(logo.shape())
              or any(logo.shape().intersects(other) for other in _beside(board, logo.face, turned_over))]
    return Check("VIK: its logo", not missing and not hidden,
                 f"not on {', '.join(sorted(missing))}" if missing else "not clear, or too thin" if hidden else
                 f"on {' and '.join(sorted(logo.face for logo in logos))}")

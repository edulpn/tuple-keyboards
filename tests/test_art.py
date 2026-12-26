"""What is printed on the half board for looks, credit and orientation."""
from dataclasses import replace

import pytest
from shapely.geometry import LineString, MultiLineString, Point

from keyboards.tuple58 import KEYBOARD
from tuple_kb.build import art, half_board
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_plugins
from tuple_kb.verify.board import as_built

DESIGN = resolve(KEYBOARD, "wired", load_plugins())
BOARD = half_board.lay_out(DESIGN)
PATTERN = {drawing.face: drawing for drawing in BOARD.drawings if drawing.name == "pattern"}
STEPS = 6                                       # lines in one parenthesis


@pytest.mark.parametrize("face", "FB")
def test_every_parenthesis_has_its_other_half(face):
    curves = [PATTERN[face].lines[i:i + STEPS] for i in range(0, len(PATTERN[face].lines), STEPS)]
    assert 60 < len(curves) < 140 and len(curves) % 2 == 0
    for left, right in zip(curves[::2], curves[1::2], strict=True):
        ends, middles = [[curve[0][0][0], curve[STEPS // 2][0][0]] for curve in (left, right)], sum(c[0][0][0] for c in (left, right)) / 2
        if face == "B":
            ends.reverse()                      # seen from behind, the second one is the left one
        (left_end, left_middle), (right_end, right_middle) = ends
        assert left_middle < left_end < middles < right_end < right_middle


@pytest.mark.parametrize("face", "FB")
def test_the_pattern_keeps_off_everything_else(face):
    lines = [LineString(line) for line in PATTERN[face].placed()]
    others = [part.move(pad.shape()) for part in BOARD.parts for pad in part.footprint.pads]
    others += [part.move(hole.shape()) for part in BOARD.parts for hole in part.footprint.holes]
    others += [body for part in BOARD.parts for side in ("up", "down") for body in part.bodies(side)]
    others += [part.move(LineString(line)) for part in BOARD.parts for on, line in part.footprint.marks if on == face]
    vias = [Point(via.at).buffer(via.size / 2) for via in BOARD.vias]
    others += [text.shape() for text in BOARD.texts if text.face == face]
    others += [drawing.shape() for drawing in BOARD.drawings if drawing.face == face and drawing.name != "pattern"]
    assert not any(MultiLineString(PATTERN[face].placed()[i:i + 2 * STEPS]).convex_hull.intersects(other)
                   for i in range(0, len(lines), 2 * STEPS) for other in (*others, *vias))
    assert all(BOARD.whole().buffer(-art.EDGE + 0.01).contains(line) for line in lines)
    assert min(line.distance(other) for line in lines for other in vias) >= art.VIA_ROOM - 0.01
    assert min(line.distance(other) for line in lines for other in others) >= art.ROOM - 0.01


@pytest.mark.parametrize("face", "FB")
def test_both_faces_give_credit(face):
    printed = {text.text for text in BOARD.texts if text.face == face}
    assert {"layout: Lily58 by kata0510", "edulpn · rev 1 · 2026", "Tuple58"} <= printed


def test_a_board_that_names_the_wrong_side_is_found():
    def failed(texts):
        board = replace(BOARD, texts=tuple(texts))
        return {found.what for side in ("lhs", "rhs") for found in as_built.half(DESIGN, board, side) if not found.ok}
    swap = {"F": "B", "B": "F"}
    said = [f"{side}: which face is up, as printed" for side in ("lhs", "rhs")]
    assert failed(BOARD.texts) == set()
    assert failed(replace(t, face=swap[t.face]) if "this side" in t.text else t for t in BOARD.texts) == set(said)
    assert failed(t for t in BOARD.texts if t.text != "lhs → sockets on this side") == {said[0]}

"""Each module's own board, and the cable from it to the half board."""
from dataclasses import replace

import pytest

from tuple_kb.build.module_board import lay_out
from tuple_kb.core.board import Placed
from tuple_kb.core.footprints import TPS43_PADS, VIK, VIK_MODULE
from tuple_kb.registry import load_keyboards, load_plugins

pytest.importorskip("pcbnew")
from tuple_kb.verify.board import modules  # noqa: E402

MODULES = {name: plugin for name, plugin in load_plugins().items() if plugin.carrier}
RULES, LINE = "KiCad's design rules", "its connector on the middle line, open to the right"


def faults(name, change=lambda board: board):
    return {found.what for found in modules.of(MODULES[name], change(lay_out(MODULES[name]))) if not found.ok}


def with_connector(board, **changes):
    return replace(board, parts=tuple(replace(p, **changes) if p.footprint is VIK_MODULE else p for p in board.parts))


@pytest.mark.parametrize("name", MODULES)
def test_it_is_right_and_each_fault_is_found(name):
    assert faults(name) == set()
    assert faults(name, lambda board: replace(board, tracks=board.tracks[1:])) == {RULES}
    assert LINE in faults(name, lambda board: with_connector(board, at=(12.0, 1.0)))
    assert LINE in faults(name, lambda board: with_connector(board, turn=-90))
    assert "parts inside the board's edge" in faults(name, lambda board: with_connector(board, at=(40.0, 0.0)))
    assert "its connector has the signals it needs" in faults(name, lambda board: with_connector(board, nets={"GND": "GND"}))


def ends(placed, face, half_turn=False):
    """Where each signal enters a connector: its height on the middle line, seen from above."""
    sign = -1 if half_turn else 1
    return {pad.name: round(sign * placed.point(pad.at)[1], 3) for pad in placed.footprint.pads if pad.name and face in pad.faces}


@pytest.mark.parametrize(("side", "face"), [("lhs", "F"), ("rhs", "B")])
@pytest.mark.parametrize("name", MODULES)
def test_the_cable_joins_equal_signals(name, side, face):
    """It leaves the half's connector, bends back over itself and enters the module's from the same side, so equal signals have
    to be at equal heights. Turning the half board over for the rhs mirrors it left to right: heights stay, and the connector's
    mouth is on the left. So the module goes in turned by half a turn there."""
    keyboard = load_keyboards()["tuple58"]
    place, bay = keyboard.places["module-connector"], keyboard.bays["inner"].box
    half = Placed("connector", VIK, (0.0, place.y - (bay.y0 + bay.y1) / 2), place.turn, {})
    module = next(part for part in lay_out(MODULES[name]).parts if part.footprint is VIK_MODULE)
    at_the_half, at_the_module = ends(half, face), ends(module, "B", half_turn=side == "rhs")
    assert len(at_the_half) == 12
    assert at_the_half == pytest.approx(at_the_module)
    assert at_the_half != pytest.approx(ends(module, "B", half_turn=side == "lhs"))         # not the other way round


def test_the_trackpads_pads_are_as_its_underside_shows():
    """Azoteq's datasheet v1.06, figures 2.1 and 2.2: from below, notch at the back, they read SDA to RDY from left to right."""
    from_below = sorted(TPS43_PADS.pads, key=lambda pad: -pad.at[0])
    assert [pad.name for pad in from_below] == ["SDA", "SCL", "VDDHI", "GND", "NRST", "RDY"]
    assert {round(b.at[0] - a.at[0], 3) for a, b in zip(from_below, from_below[1:], strict=False)} == {-2.0}

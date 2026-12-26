"""Each module's own board, and the cable from it to the half board."""
from dataclasses import replace
from itertools import combinations

import pytest

from tuple_kb.build.module_board import lay_out
from tuple_kb.core.board import Placed
from tuple_kb.core.footprints import FOOTPRINTS, TPS43_PADS, VIK, VIK_MODULE
from tuple_kb.core.resolver import ResolveError, resolve
from tuple_kb.registry import load_keyboards, load_plugins

pytest.importorskip("pcbnew")
from tuple_kb.verify.board import contacts, modules  # noqa: E402

MODULES = {name: plugin for name, plugin in load_plugins().items() if plugin.carrier}
RULES, LINE = "KiCad's design rules", "its connector on the middle line, open to the right"
SIGNALS = "its connector has the signals and the supply it needs, each on its own contact"
MET = "its parts' contacts meet their nets"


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


@pytest.mark.parametrize("name", MODULES)
def test_a_wrong_net_is_found(name):
    connector = next(part for part in lay_out(MODULES[name]).parts if part.footprint is VIK_MODULE)
    nets = dict(connector.nets)
    assert SIGNALS in faults(name, lambda board: with_connector(board, nets={k: v for k, v in nets.items() if k != "GND"}))
    assert SIGNALS in faults(name, lambda board: with_connector(board, nets={**nets, "GPIO1": nets["GPIO2"], "GPIO2": nets["GPIO1"]}))
    assert SIGNALS in faults(name, lambda board: with_connector(board, nets={**nets, "5V": "GND"}))
    wanted = [net for net, _ in contacts.MODULES[name]]
    for one, other in combinations(sorted(set(wanted)), 2):
        swap = {one: other, other: one}
        assert MET in faults(name, lambda board, swap=swap: replace(board, parts=tuple(
            p if p.footprint is VIK_MODULE else replace(p, nets={k: swap.get(str(v), v) for k, v in p.nets.items()}) for p in board.parts)))


def test_a_module_whose_contacts_are_not_written_down_is_found():
    module = replace(MODULES["knob-ec11"], id="another")
    assert {found.what for found in modules.of(module, lay_out(module)) if not found.ok} == {MET}


def test_a_screw_on_the_connector_is_found():
    module = MODULES["knob-ec11"]
    moved = replace(module, carrier=replace(module.carrier, screws=((14.0, 4.0),)))
    assert "screw heads clear of parts and copper" in {found.what for found in modules.of(moved, lay_out(module)) if not found.ok}


def test_names_beside_the_wrong_pads_are_found():
    swap = {"RDY": "SDA", "SDA": "RDY"}
    assert faults("trackpad-tps43", lambda board: replace(board, texts=tuple(
        replace(text, text=swap.get(text.text, text.text)) for text in board.texts))) == {"pads' names beside their pads"}


def test_a_joint_under_the_connector_is_found():
    header = Placed("header", FOOTPRINTS["header-2"], (13.0, 0.0), 0, {})
    assert "no part over another one's joints" in faults("trackpad-tps43", lambda board: replace(board, parts=(*board.parts, header)))


@pytest.mark.parametrize("outline", [(-10.0, -10.0, 24.0, 10.0), (-10.0, -10.0, 10.0, 23.0)])
def test_a_board_larger_than_the_bay_is_refused(outline):
    knob = MODULES["knob-ec11"]
    plugins = {**load_plugins(), knob.id: replace(knob, carrier=replace(knob.carrier, outline=outline))}
    with pytest.raises(ResolveError, match="bay-fit"):
        resolve(load_keyboards()["tuple58"], "wired", plugins)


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

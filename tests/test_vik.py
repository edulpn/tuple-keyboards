"""What VIK asks of each board with its connector, and that every way of missing it is found."""
from dataclasses import replace

import pytest

from tuple_kb.build import half_board, module_board
from tuple_kb.core import vik as artwork
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.board import vik

PLUGINS = load_plugins()
MODULES = {name: plugin for name, plugin in PLUGINS.items() if plugin.carrier}
LOGO, PULLED = "VIK: its logo", "VIK: pull-ups for I2C, if it uses that"


def half():
    return half_board.lay_out(resolve(load_keyboards()["tuple58"], "wired", PLUGINS))


def connector(board):
    return next(part for part in board.parts if part.ref in ("connector", "module-connector"))


def faults(board, **changes):
    asked = vik.keyboard if board.name == "tuple58" else vik.module
    return {found.what for found in asked(board, replace(connector(board), **changes)) if not found.ok}


@pytest.mark.parametrize("name", MODULES)
def test_a_modules_board_keeps_to_it(name):
    board = module_board.lay_out(MODULES[name])
    face = "F" if name == "trackball-34" else "B"
    order = f"VIK: the connector's contacts on face {face}"
    plug = connector(board)
    turned = replace(plug.footprint, pads=tuple(replace(pad, at=(-pad.at[0], pad.at[1])) for pad in plug.footprint.pads))
    other_way = replace(plug.footprint, pads=tuple(replace(pad, at=(pad.at[0], -pad.at[1])) for pad in plug.footprint.pads))
    assert faults(board) == set()
    assert faults(board, footprint=turned) == {order}
    assert faults(board, footprint=other_way) == {order}
    assert faults(board, nets={**plug.nets, "GPIO1": plug.nets["GPIO2"]}) == {order}


def test_the_half_board_keeps_to_it():
    board = half()
    nets = connector(board).nets
    both = {f"VIK: the connector's contacts on face {face}" for face in "FB"}
    assert faults(board) == set()
    assert faults(board, nets={name: net for name, net in nets.items() if name != "CS"}) == both
    assert faults(board, nets={**nets, "SDA": nets["SCL"], "SCL": nets["SDA"]}) == both
    assert faults(replace(board, drawings=board.drawings[:1])) == {LOGO}


@pytest.mark.parametrize("face", "FB")
@pytest.mark.parametrize("part", ["module-connector", "controller"])
def test_a_logo_under_a_part_of_either_half_is_found(part, face):
    board = half()
    x, y = next(p.at for p in board.parts if p.ref == part)
    x += 2.0 if part == "module-connector" else 0.0
    logos = tuple(replace(logo, at=(x, y)) if logo.name == "VIK" and logo.face == face else logo for logo in board.drawings)
    assert faults(replace(board, drawings=logos)) == {LOGO}


@pytest.mark.parametrize("change", [
    lambda logo: replace(logo, name="tuple"), lambda logo: replace(logo, width=0.1), lambda logo: replace(logo, at=(40.0, 0.0)),
    lambda logo: replace(logo, at=(7.0, 2.5))], ids=["missing", "thin", "beside the board", "on a pin"])
def test_a_logo_that_nobody_sees_is_found(change):
    board = module_board.lay_out(MODULES["knob-ec11"])
    assert faults(replace(board, drawings=tuple(map(change, board.drawings)))) == {LOGO}


def test_i2c_without_pull_ups_is_found():
    board = module_board.lay_out(MODULES["trackpad-tps43"])
    assert faults(replace(board, parts=tuple(part for part in board.parts if part.ref != "pull-up-sda"))) == {PULLED}


def test_the_logo_reads_the_right_way_on_both_faces():
    front, back = (artwork.logo((10.0, 5.0), face).placed() for face in "FB")
    for one, other in zip(front, back, strict=True):
        for (x, y), (mirrored, same) in zip(one, other, strict=True):
            assert (x + mirrored, y) == (pytest.approx(20.0), same)

"""No print crosses a pad, a hole or a via, on any board, and one that does is found."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from tuple_kb.build import half_board, module_board
from tuple_kb.core.board import Drawing, Text
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins

pytest.importorskip("pcbnew")
from tuple_kb.backends import kicad  # noqa: E402
from tuple_kb.verify.board import rules  # noqa: E402

PLUGINS = load_plugins()
MODULES = [name for name, plugin in PLUGINS.items() if plugin.carrier]


def lay_out(name):
    if name in MODULES:
        return module_board.lay_out(PLUGINS[name])
    return half_board.lay_out(resolve(load_keyboards()[name], "wired", PLUGINS))


def crowded(board) -> bool:
    with TemporaryDirectory() as folder:
        kicad.write(board, path := Path(folder) / "board.kicad_pcb")
        return not rules.whole_prints(path).ok


def dash(at, face):
    """A short line across it."""
    return Drawing("dash", (((-0.5, 0.0), (0.5, 0.0)),), at, face, 0.15)


@pytest.mark.parametrize("name", ["tuple58", *MODULES])
def test_every_print_is_whole(name):
    assert not crowded(lay_out(name))


@pytest.mark.parametrize("face", "FB")
@pytest.mark.parametrize("name", ["tuple58", "trackball-34"])
def test_a_print_across_a_via_or_a_hole_is_found(name, face):
    board = lay_out(name)
    via = board.vias[0].at
    screw = next(hole.at for hole in board.holes if hole.size[0] < 3)
    assert crowded(replace(board, texts=(*board.texts, Text("I", via, face))))
    for at in (via, screw):
        assert crowded(replace(board, drawings=(*board.drawings, dash(at, face))))


def test_a_print_in_a_cutout_beside_one_or_off_the_board_is_found():
    board = lay_out("tuple58")
    led = next(part for part in board.parts if part.ref == "key-leds-00")
    opening = next(hole for hole in board.holes if hole.size[0] > 3)
    x, y = led.point((0.0, -5.05))                              # its cutout is 3.6 mm wide
    over = opening.at[1] + opening.size[1] / 2
    for at, found in (((x, y), True), ((x, y + 1.6 + 0.075 + 0.05), True), ((opening.at[0], over + 0.075 + 0.05), True),
                      ((opening.at[0], over + 0.075 + 0.25), False), (opening.at, True), ((x - 60, y), True)):
        for face in "FB":
            assert crowded(replace(board, texts=(), drawings=(dash(at, face),))) == found, (at, face)


def test_a_print_on_a_pad_that_is_on_the_other_face_only_is_fine():
    board = lay_out("trackpad-tps43")
    connector = next(part for part in board.parts if part.ref == "connector")
    tab = connector.point(max((pad for pad in connector.footprint.pads if pad.faces == "B"), key=lambda pad: pad.size[0]).at)
    for face, found in (("F", False), ("B", True)):
        assert crowded(replace(board, texts=(), drawings=(dash(tab, face),))) == found


@pytest.mark.parametrize(("away", "found"), [(0.10, True), (0.20, False)])
def test_how_near_a_print_may_be_to_a_pad(away, found):
    board = lay_out("knob-ec11")
    board = replace(board, texts=(), drawings=())
    encoder = next(part for part in board.parts if part.footprint.id == "ec11-switch")
    x, y = encoder.point((7.0, 2.5))                            # a round pad, 2 mm across
    line = Drawing("line", (((0.0, -0.5), (0.0, 0.5)),), (x + 1.0 + away + 0.075, y), "B", 0.15)
    assert crowded(replace(board, drawings=(line,))) == found

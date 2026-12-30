"""Each module's own board, and the cable from it to the half board."""
from dataclasses import replace
from itertools import combinations

import pytest

from tuple_kb.build.module_board import lay_out
from tuple_kb.core import parts, straps
from tuple_kb.core.board import Placed
from tuple_kb.core.footprints import FOOTPRINTS, PORT, PORT_MODULE, PORT_MODULE_ABOVE, TPS43_PADS
from tuple_kb.core.resolver import ResolveError, resolve
from tuple_kb.registry import load_keyboards, load_plugins

pytest.importorskip("pcbnew")
from tuple_kb.verify.board import contacts, modules  # noqa: E402

MODULES = {name: plugin for name, plugin in load_plugins().items() if plugin.carrier}
RULES, LINE = "KiCad's design rules", "its connector on the middle line, open to the "
# where the connector sits: the board's face, where it opens to, and how often the cable has turned over on its way there. It leaves
# the half's connector to the right. To the trackball's it goes down through the opening and back to the left under the board, and
# turns over once more to go in from there
CONNECTORS = {PORT_MODULE: ("B", "right", 1), PORT_MODULE_ABOVE: ("F", "left", 2)}
SIGNALS = "its connector has the signals and the supply it needs, each on its own contact"
MET = "its parts' contacts meet their nets"


def faults(name, change=lambda board: board):
    return {found.what for found in modules.of(MODULES[name], change(lay_out(MODULES[name]))) if not found.ok}


def with_connector(board, **changes):
    return replace(board, parts=tuple(replace(p, **changes) if p.footprint in CONNECTORS else p for p in board.parts))


def connector_of(name):
    return next(part for part in lay_out(MODULES[name]).parts if part.footprint in CONNECTORS)


@pytest.mark.parametrize("name", MODULES)
def test_it_is_right_and_each_fault_is_found(name):
    assert faults(name) == set()
    assert faults(name, lambda board: replace(board, tracks=board.tracks[1:])) == {RULES}
    connector = connector_of(name)
    line = LINE + CONNECTORS[connector.footprint][1]
    assert line in faults(name, lambda board: with_connector(board, at=(connector.at[0], 1.0)))
    assert line in faults(name, lambda board: with_connector(board, turn=-connector.turn))
    assert "parts inside the board's edge" in faults(name, lambda board: with_connector(board, at=(40.0, 0.0)))


def test_a_connector_too_near_to_pins_that_are_soldered_by_hand_is_found():
    x, y = connector_of("trackball-34").at
    found = faults("trackball-34", lambda board: with_connector(board, at=(x + 0.1, y)))
    assert "pins to solder clear of the connector's contacts" in found


def test_shorter_pads_do_not_hide_the_legs_on_them():
    """The connector's metal reaches as far whatever its pads."""
    board, connector = lay_out(MODULES["trackball-34"]), connector_of("trackball-34")
    short = replace(PORT_MODULE_ABOVE, pads=tuple(replace(pad, size=(0.28, 0.2)) if pad.name else pad for pad in PORT_MODULE_ABOVE.pads))
    assert modules.solderable(board, replace(connector, footprint=short)).ok
    assert not modules.solderable(board, replace(connector, footprint=short, at=(connector.at[0] + 0.2, 0.0))).ok


def test_a_value_between_two_parts_is_found():
    def halfway(board):
        moved = (replace(t, at=(t.at[0], 6.7)) if t.text == "100n" and 6 < t.at[1] < 7 else t for t in board.texts)
        return replace(board, texts=tuple(moved))
    assert faults("trackball-34", halfway) == {"resistors', capacitors' and regulators' values beside them"}


def test_small_parts_that_look_as_if_they_lay_across_are_found():
    """Four pads in a square, 0.5 mm apart one way and 0.8 mm the other."""
    def without_lines(board):
        return replace(board, parts=tuple(replace(p, footprint=replace(p.footprint, marks=())) for p in board.parts))
    apart = "small parts side by side show which way they lie"
    assert {name for name in MODULES if apart in faults(name, without_lines)} == {"knob-oled", "trackball-34", "trackpad-tps43"}


def with_parts(name, **others):
    """The faults of a module whose carrier has other parts at some places. Its copper stays."""
    module = MODULES[name]
    places = {ref: replace(place, part=others.get(ref.replace("-", "_"), place.part)) for ref, place in module.carrier.parts.items()}
    changed = replace(module, carrier=replace(module.carrier, parts=places))
    return {found.what for found in modules.of(changed, lay_out(module)) if not found.ok}


def test_a_wrong_part_is_found():
    fed, numbers = "each regulator gives what its line is called", "the makers' numbers are those of the values wanted"
    assert fed in with_parts("trackball-34", regulator=parts.REGULATOR_3V0, regulator_io=parts.REGULATOR_1V8)
    assert numbers in with_parts("trackball-34", regulator_io=replace(parts.REGULATOR_3V0, maker="XC6206P332MR-G"))
    assert numbers in with_parts("trackball-34", resistor_mosi=replace(parts.SHARED_LINE, maker=parts.LED_RESISTOR.maker))
    assert numbers in with_parts("trackpad-tps43", pull_up_scl=replace(parts.PULL_UP, lcsc=parts.PORT_CONNECTOR.lcsc))
    for wrong in (parts.KNOB_PULL_UP, parts.LED_RESISTOR):
        assert "I2C's pull-ups are right for its speed" in with_parts("trackpad-tps43", pull_up_sda=wrong)


def test_a_module_that_doesnt_say_clearly_what_it_is_is_found():
    told = "it says what it is, whatever the controller's pull-ups"
    weak = replace(MODULES["knob-ec11"].carrier.parts["strap-miso"], part=parts.KNOB_PULL_UP)
    ball = MODULES["trackball-34"].carrier.parts["resistor-mosi"]

    def wrong(name, **others):
        carrier = replace(MODULES[name].carrier, parts={**MODULES[name].carrier.parts, **others})
        module = replace(MODULES[name], carrier=carrier)
        return told in {found.what for found in modules.of(module, lay_out(MODULES[name])) if not found.ok}
    assert wrong("knob-ec11", **{"strap-miso": weak})
    assert wrong("trackball-34", **{"resistor-mosi": replace(ball, nets={"1": "miso", "2": "3V3"})})
    assert not wrong("trackball-34", **{"resistor-mosi": replace(ball, nets={"1": "module-cs", "2": "3V3"})})       # not selected: fine
    knob = MODULES["knob-oled"]
    high = replace(knob.carrier.parts["strap-cs"], nets={"1": "module-cs", "2": "3V3"})
    low = knob.carrier.parts["strap-cs"]
    turned = replace(low, nets={"1": "GND", "2": "module-cs"})
    capacitor, floating = replace(low, part=parts.LED_CAPACITOR), replace(low, nets={"1": "module-cs", "2": "module-cs"})
    for found, why in (({"strap-cs": high}, "holds CS high"), ({"strap-cs": capacitor}, "strap-cs isn't a resistor"),
                       ({"strap-cs": floating}, "strap-cs isn't a resistor"),
                       ({"strap-cs": low, "strap-2": turned}, "two resistors that hold")):
        with pytest.raises(ValueError, match=why):
            straps.of(replace(knob, carrier=replace(knob.carrier, parts=found)))
        assert "strap-2" in found or wrong("knob-oled", **found)        # that one has no place on the board
    assert straps.of(replace(knob, carrier=replace(knob.carrier, parts={"strap-cs": turned}))) == straps.of(knob)
    assert wrong("knob-ec11", diode=replace(capacitor, nets={"1": "miso", "2": "GND"}))
    assert wrong("knob-ec11", diode=replace(low, nets={"1": "miso", "2": "GND", "3": "sda"}))


@pytest.mark.parametrize("name", contacts.MODULE_HOLES)
def test_a_hole_too_narrow_for_its_pin_is_found(name):
    def narrower(board):
        return replace(board, parts=tuple(replace(p, footprint=replace(p.footprint, pads=tuple(
            replace(pad, drill=pad.drill and tuple(0.8 * way for way in pad.drill)) for pad in p.footprint.pads))) for p in board.parts))
    assert MET in faults(name, narrower)


@pytest.mark.parametrize("name", MODULES)
def test_a_wrong_net_is_found(name):
    connector = connector_of(name)
    nets = dict(connector.nets)
    assert SIGNALS in faults(name, lambda board: with_connector(board, nets={k: v for k, v in nets.items() if k != "GND"}))
    one, other = [contact for contact, net in nets.items() if contact not in ("GND", "3V3", "RAW")][:2]
    assert SIGNALS in faults(name, lambda board: with_connector(board, nets={**nets, one: nets[other], other: nets[one]}))
    assert SIGNALS in faults(name, lambda board: with_connector(board, nets={**nets, "AUX": "GND"}))
    wanted = [net for net, _ in contacts.MODULES[name]]
    for one, other in combinations(sorted(set(wanted)), 2):
        swap = {one: other, other: one}
        assert MET in faults(name, lambda board, swap=swap: replace(board, parts=tuple(
            p if p.footprint in CONNECTORS else replace(p, nets={k: swap.get(str(v), v) for k, v in p.nets.items()}) for p in board.parts)))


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


@pytest.mark.parametrize("name, value", [("trackpad-tps43", "100n"), ("trackpad-tps43", "4k7"), *(
    ("trackball-34", value) for value in ("4k7", "100n", "10n", "10u", "4u7", "1V8", "3V0"))])
def test_a_value_that_is_missing_or_wrong_is_found(name, value):
    values = "resistors', capacitors' and regulators' values beside them"
    assert faults(name, lambda board: replace(board, texts=tuple(t for t in board.texts if t.text != value))) == {values}
    assert values in faults(name, lambda board: replace(board, texts=tuple(replace(t, at=(t.at[0] + 4, t.at[1])) for t in board.texts)))


def test_the_trackballs_sensor_has_its_first_pin_marked():
    """On the side it goes in from. It also fits the holes turned by half a turn, but not from the other side."""
    pads = FOOTPRINTS["pmw3610-below"].pads
    holes = {(round(x, 2), round(y, 2)) for x, y in (pad.at for pad in pads)}

    def fits(x, y):
        moved = [(x * a, y * b) for a, b in holes]
        first, corner = min(moved), min(holes)
        return {(round(a + corner[0] - first[0], 2), round(b + corner[1] - first[1], 2)) for a, b in moved} == holes
    assert (fits(1, 1), fits(-1, -1), fits(-1, 1), fits(1, -1)) == (True, True, False, False)
    board = lay_out(MODULES["trackball-34"])
    sensor, mark = next(p for p in board.parts if p.ref == "sensor"), next(t for t in board.texts if t.text == "PIN 1")
    away = {pad.name: mark.shape().distance(sensor.move(pad.shape())) for pad in pads}
    assert mark.face == "B" and min(away, key=away.get) == "+VCSEL" and away["+VCSEL"] < 1.0


def test_a_joint_under_the_connector_is_found():
    pads = Placed("pads", TPS43_PADS, (13.0, 0.0), 0, {})
    assert "no part over another one's joints" in faults("trackpad-tps43", lambda board: replace(board, parts=(*board.parts, pads)))


@pytest.mark.parametrize("outline", [(-10.0, -10.0, 24.0, 10.0), (-10.0, -10.0, 10.0, 23.0)])
def test_a_board_larger_than_the_bay_is_refused(outline):
    knob = MODULES["knob-ec11"]
    plugins = {**load_plugins(), knob.id: replace(knob, carrier=replace(knob.carrier, outline=outline))}
    with pytest.raises(ResolveError, match="bay-fit"):
        resolve(load_keyboards()["tuple58"], "wired", plugins)


def ends(placed, face, half_turn=False):
    """Which signal enters a connector at each height on the middle line, seen from above."""
    sign = -1 if half_turn else 1
    return {round(sign * placed.point(pad.at)[1], 2) + 0.0: pad.name for pad in placed.footprint.pads if pad.name and face in pad.faces}


@pytest.mark.parametrize(("side", "face"), [("lhs", "F"), ("rhs", "B")])
@pytest.mark.parametrize("name", MODULES)
def test_the_cable_joins_equal_signals(name, side, face):
    """However often it turns over, each of its lines stays at its height on the middle line, so equal signals have to be at equal
    heights. Its contacts are on one side, and face the board in both connectors. Turning the half board over for the rhs mirrors it left
    to right: heights stay, and the connector's mouth is on the left. So the module goes in turned by half a turn there."""
    keyboard = load_keyboards()["tuple58"]
    place, bay = keyboard.places["module-connector"], keyboard.bays["inner"].box
    half = Placed("connector", PORT, (0.0, place.y - (bay.y0 + bay.y1) / 2), place.turn, {})
    module = connector_of(name)
    on, _, turned_over = CONNECTORS[module.footprint]
    at_the_half, at_the_module = ends(half, face), ends(module, on, half_turn=side == "rhs")
    assert (turned_over % 2 == 1) == (on == "B"), "they face down in the half's, and up only where the module's board is above"
    assert len(at_the_half) == 22
    assert at_the_half == at_the_module
    assert at_the_half != ends(module, on, half_turn=side == "lhs")         # not the other way round


def test_the_trackpads_pads_are_as_its_underside_shows():
    """Azoteq's datasheet v1.06, figures 2.1 and 2.2: from below, notch at the back, they read SDA to RDY from left to right."""
    from_below = sorted(TPS43_PADS.pads, key=lambda pad: -pad.at[0])
    assert [pad.name for pad in from_below] == ["SDA", "SCL", "3V3", "GND", "RST", "RDY"]
    assert {round(b.at[0] - a.at[0], 3) for a, b in zip(from_below, from_below[1:], strict=False)} == {-2.0}

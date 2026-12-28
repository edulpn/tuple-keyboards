"""The half board passes its checks, and each of them fails on a board broken for it."""
import json
from dataclasses import replace
from functools import cache
from hashlib import sha256
from zipfile import ZipFile

import pytest
from shapely.geometry import LineString, Point, Polygon, box

from tuple_kb.backends import kicad
from tuple_kb.build import order
from tuple_kb.build.half_board import antenna, lay_out
from tuple_kb.core import parts
from tuple_kb.core.board import Area, Track, Via, Wire
from tuple_kb.core.footprints import PORT
from tuple_kb.core.keyboard import Place
from tuple_kb.core.resolver import resolve
from tuple_kb.core.signals import Jumper
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.verify.board import as_built, contacts, copper, fit, prints
from tuple_kb.verify.board.numbers import part_numbers
from tuple_kb.verify.board.resistance import SHEET_OHMS, Sheet, ohms

pcbnew = pytest.importorskip("pcbnew")
KEYBOARDS = load_keyboards()
BUILDS = [(keyboard, build) for keyboard, k in KEYBOARDS.items() for build in k.builds]
LIBRARY = "/usr/share/kicad/footprints"


@cache
def design(build, keyboard="tuple58"):
    return resolve(KEYBOARDS[keyboard], build, load_plugins())


@cache
def board(build="wired-rgb"):
    return lay_out(design(build))


def failed(build, changed):
    half = [c for side in ("lhs", "rhs") for c in as_built.half(design(build), changed, side)]
    return {c.what for c in (*half, *as_built.link(changed)) if not c.ok}


@pytest.mark.parametrize(("keyboard", "build"), BUILDS)
def test_both_halves_go_together(keyboard, build):
    assert [c for c in as_built.checks(design(build, keyboard)) if not c.ok] == []


@pytest.mark.parametrize("keyboard", KEYBOARDS)
def test_every_build_has_the_same_board(keyboard):
    boards = [lay_out(design(build, keyboard)) for build in KEYBOARDS[keyboard].builds]
    assert all(other == boards[0] for other in boards)


@pytest.mark.parametrize(("build", "ref", "one", "other", "what"), [
    ("wireless", "battery-socket", "+", "-", "battery socket"),
    ("wireless", "battery-switch", "1", "2", "battery switch"),
    ("wired-rgb", "led-buffer", "2", "4", "LED buffer"),
    ("wired-rgb", "key-leds-00", "DIN", "DOUT", "LEDs"),
    ("wired-rgb", "module-connector", "SDA", "SCL", "module connector"),
    ("wired-rgb", "link-jack", "5V", "GND", "link jack's supply"),
    ("wired-rgb", "reset-button", "1", "2", "reset button"),
    ("wired-rgb", "controller", "D2", "D3", "controller"),
    ("wired-rgb", "key-switches-00", "COL", None, "switches"),
    ("wireless", "key-diodes-00", "A", "K", "diodes"),
])
def test_a_wrong_net_is_found_on_both_halves(build, ref, one, other, what):
    def change(part):
        nets = dict(part.nets)
        nets[one], swapped = nets[other] if other else "GND", nets[one]
        return replace(part, nets=nets | ({other: swapped} if other else {}))
    parts = tuple(change(p) if p.ref == ref else p for p in board(build).parts)
    assert {f"lhs: {what}", f"rhs: {what}"} <= failed(build, replace(board(build), parts=parts))


def test_a_battery_that_reaches_more_than_the_controller_is_found():
    wireless, fuse = design("wireless"), design("wired").halves["lhs"].parts["link-fuse"]
    parts = {p.ref: p for p in board().parts}
    halves = {side: replace(half, jumpers={**half.jumpers, Jumper.FIVE_VOLTS: True}, parts={**half.parts, "link-fuse": fuse})
              for side, half in wireless.halves.items()}
    found = {c.what: c for c in as_built.half(replace(wireless, halves=halves), board(), "lhs") if not c.ok}
    assert "it reaches link-fuse" in found["lhs: battery's reach"].found
    parts["reset-button"] = replace(parts["reset-button"], nets=dict.fromkeys(parts["reset-button"].nets, "RAW"))
    assert "lhs: battery's reach" in failed("wireless", replace(board(), parts=tuple(parts.values())))


@pytest.mark.parametrize(("ref", "pad"), [("key-diodes-00", "K"), ("key-leds-00", "GND"), ("led-buffer", "1")])
def test_a_mark_is_beside_the_pad_it_stands_for(ref, pad):
    footprint = next(p.footprint for p in board().parts if p.ref == ref)
    for face, line in footprint.marks:
        near = min((p for p in footprint.pads if face in p.faces), key=lambda p: p.shape().distance(LineString(line)))
        assert near.name == pad
    assert {face for face, _ in footprint.marks} == {"F", "B"}


# ---------------------------------------------------------------- the prints
def printed(change):
    return {c.what for c in prints.checks(replace(board(), texts=tuple(change(t) for t in board().texts))) if not c.ok}


def test_the_prints_are_right():
    assert printed(lambda t: t) == set()


@pytest.mark.parametrize(("one", "other", "what"), [
    ("+", "-", "+ and - at the battery's holes"),
    ("5V", "RHS", "labels beside their own parts"),
    ("680", "560p", "labels beside their own parts"),
    ("RAW", "GND", "names at the holes to measure"),
    ("D0", "D1", "names at the holes to measure"),
])
def test_two_prints_the_wrong_way_round_are_found(one, other, what):
    assert printed(lambda t: replace(t, text={one: other, other: one}.get(t.text, t.text))) == {what}


@pytest.mark.parametrize("face", ["F", "B"])
def test_a_print_missing_on_one_face_is_found(face):
    for text, what in (("+", "+ and - at the battery's holes"), ("FUSE", "labels beside their own parts"),
                       ("VCC", "names at the holes to measure")):
        assert printed(lambda t, text=text: replace(t, text="") if (t.text, t.face) == (text, face) else t) == {what}


def test_a_mark_under_the_socket_and_a_label_between_two_parts_are_found():
    assert printed(lambda t: replace(t, at=(t.at[0], 14.8)) if t.text == "+" else t) == {"+ and - at the battery's holes"}
    for x in (118.6, 110.0):                    # at the switch's other end, and hidden under it
        assert printed(lambda t, x=x: replace(t, at=(x, 24.0)) if t.text == "ON" else t) == {"ON at the battery switch"}
    middle = (143.4, (18.2 + 14.9) / 2)
    assert printed(lambda t: replace(t, at=middle) if t.text == "680" and t.at[1] > 14 else t) == {"labels beside their own parts"}


# ---------------------------------------------------------------- what fits beside what
def misfits(changed, screws=None, ground=(), places=None):
    d = design("wired-rgb")
    keyboard = replace(d.keyboard, screws=screws or d.keyboard.screws, places={**d.keyboard.places, **(places or {})})
    return {c.what for c in fit.checks(replace(d, keyboard=keyboard), changed, list(ground)) if not c.ok}


def moved(ref, at):
    return replace(board(), parts=tuple(replace(p, at=at) if p.ref == ref else p for p in board().parts))


def test_everything_fits_and_each_misfit_is_found():
    whole = board()
    screws, room = "screw heads clear of parts and copper", antenna(design("wired-rgb"))
    assert misfits(whole) == set()
    assert "parts apart from each other" in misfits(moved("link-jack", (131.0, 10.0)))
    assert "parts inside the board's edge" in misfits(moved("reset-button", (152.0, -5.0)))
    assert misfits(whole, screws=((129.0, 16.2),)) == {screws}
    across = Track("RST", "F", 0.25, ((125.0, -31.0), (139.0, -31.0)))             # the bay's opening
    assert misfits(replace(whole, tracks=(*whole.tracks, across))) == {"tracks clear of the board's edge and openings"}
    assert misfits(whole, places={"module-connector": Place(112.0, -18.0, 90)}) == {"module connector on the bay's middle line"}
    x, y = design("wired-rgb").keyboard.screws[0]
    assert misfits(replace(whole, tracks=(*whole.tracks, Track("RST", "F", 0.25, ((x - 3, y + 1.5), (x + 3, y + 1.5)))))) == {screws}
    assert misfits(whole, ground=[Area("GND", "F", room)]) == {"no ground round the antenna"}
    across = Track("row0", "F", 2.0, ((room.bounds[0], -6.0), (room.bounds[2], -6.0)))
    assert "tracks round the antenna" in misfits(replace(whole, tracks=(*whole.tracks, across)))


def test_a_solder_jumper_gets_no_paste(tmp_path):
    path = tmp_path / "board.kicad_pcb"
    kicad.write(board(), path)
    with_paste = {f.GetReference() for f in pcbnew.LoadBoard(str(path)).GetFootprints() for p in f.Pads() if p.IsOnLayer(pcbnew.F_Paste)}
    assert "link-fuse" in with_paste and not any(ref.startswith("jumper-") for ref in with_paste)


def test_the_order_files_repeat(tmp_path):
    archives = [order.files([design("wired")], tmp_path / n)[1] for n in "ab"]
    first, second = (sha256(archive.read_bytes()).hexdigest() for archive in archives)      # a diff of them would take minutes
    assert first == second
    names = ZipFile(archives[0]).namelist()
    for wanted in ("F_Cu", "B_Cu", "F_Mask", "B_Mask", "F_Paste", "B_Paste", "F_Silkscreen", "B_Silkscreen", "Edge_Cuts", "-PTH", "-NPTH"):
        assert sum(wanted in name for name in names) == 1, wanted
    job, = (name for name in names if name.endswith(".gbrjob"))
    assert "2000-01-01" in json.loads(ZipFile(archives[0]).read(job))["Header"]["CreationDate"]


def test_a_link_that_does_not_cross_is_found():
    parts = {p.ref: p for p in board().parts}
    jack = parts["link-jack"]
    other = {"D+": "D-", "D-": "D+"}
    pads = tuple(replace(pad, name=other.get(pad.name, pad.name)) if pad.at[1] < -1 else pad for pad in jack.footprint.pads)
    parts["link-jack"] = replace(jack, footprint=replace(jack.footprint, pads=pads))
    assert {"link cable: D+", "link cable: D-"} <= failed("wired-rgb", replace(board(), parts=tuple(parts.values())))


# the jack's crossing, the switch and the button are the same mirrored; every other part has to go in as drawn
@pytest.mark.parametrize("part", sorted(set(contacts.FITTED) - {"usb-c-jack", "slide-switch", "button-6mm"}))
def test_a_part_mirrored_is_found(part, monkeypatch):
    fitted = contacts.FITTED[part]
    mirrored = replace(fitted, contacts=tuple((name, (-x, y)) for name, (x, y) in fitted.contacts))
    monkeypatch.setitem(contacts.FITTED, part, mirrored)
    build = "wireless" if part.startswith("nice") else "wired-rgb"
    assert failed(build, board(build))


def test_either_cable_connector_fits_the_pads():
    """JUSHUO's AFC01, XUNPU's FPC-05F and Hirose's FH12: with the contacts lined up, three quarters of each recommended pad is there."""
    jushuo, xunpu = ([*((-5.25 + i * 0.5, 2.038, 0.3, long) for i in range(22)), *((side * 6.95, y, 2.0, high) for side in (-1, 1))]
                     for long, y, high in ((1.3, -0.642, 1.6), (1.25, -0.542, 2.5)))
    library = pcbnew.FootprintLoad(f"{LIBRARY}/Connector_FFC-FPC.pretty", "Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal")
    hirose = [(*(pcbnew.ToMM(v) for v in (p.GetPosition().x, -p.GetPosition().y, p.GetSize().x, p.GetSize().y)),) for p in library.Pads()]
    ours = [pad.shape() for pad in PORT.pads if pad.faces == "F"]
    for pads in (jushuo, xunpu, hirose):
        assert len(pads) == len(ours) == 24
        up = 2.038 - max(y for _, y, _, _ in pads)
        for x, y, wide, high in pads:
            theirs = box(x - wide / 2, y + up - high / 2, x + wide / 2, y + up + high / 2)
            assert max(theirs.intersection(pad).area for pad in ours) > 0.75 * theirs.area


@pytest.mark.parametrize(("part", "library", "name", "numbers"), [
    ("sn74lv1t34", "Package_TO_SOT_SMD", "SOT-23-5_HandSoldering", {"A": "2", "GND": "3", "Y": "4", "VCC": "5"}),
    ("pesd5v0u1ba", "Diode_SMD", "D_SOD-323_HandSoldering", {"1": "1", "2": "2"}),
    ("smd1206p050tf", "Fuse", "Fuse_1206_3216Metric_Pad1.42x1.75mm_HandSolder", {"1": "1", "2": "2"}),
    ("sk6812-mini-e", "LED_SMD", "LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount", {"VDD": "1", "DOUT": "2", "GND": "3", "DIN": "4"}),
    ("port-fpc-22", "Connector_FFC-FPC", "Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal",
     {name: " ".join(str(n) for n, (other, _) in enumerate(contacts.FITTED["port-fpc-22"].contacts, 1) if other == name)
      for name, _ in contacts.FITTED["port-fpc-22"].contacts}),
    ("usb-c-jack", "Connector_USB", "USB_C_Receptacle_GCT_USB4085",
     {"GND": "A1 A12 B1 B12", "5V": "A4 A9 B4 B9", "D+": "A6 B6", "D-": "A7 B7"}),
    ("slide-switch", "Button_Switch_THT", "SW_CK_JS202011AQN_DPDT_Angled", {"end": "1 6", "common": "2 5", "other end": "3 4"}),
    ("button-6mm", "Button_Switch_THT", "SW_PUSH_6mm", {"a": "1", "b": "2"}),
])
def test_the_contacts_are_those_of_kicads_library(part, library, name, numbers):
    """Moved and turned at will, but never mirrored."""
    pads = [(p.GetNumber(), complex(pcbnew.ToMM(p.GetPosition().x), -pcbnew.ToMM(p.GetPosition().y)))
            for p in pcbnew.FootprintLoad(f"{LIBRARY}/{library}.pretty", name).Pads()]
    theirs = {contact: [at for number, at in pads if number in wanted.split()] for contact, wanted in numbers.items()}
    ours = {contact: [complex(*at) for c, at in contacts.FITTED[part].contacts if c == contact] for contact in numbers}
    middle = [sum(sum(at.values(), [])) / sum(map(len, at.values())) for at in (theirs, ours)]

    def fits(turn):
        return all(len(theirs[c]) == len(ours[c]) and all(min(abs((t - middle[0]) * turn - (o - middle[1])) for o in ours[c]) < 0.1
                                                          for t in theirs[c]) for c in numbers)
    assert any(fits(turn) for turn in (1, 1j, -1, -1j))


# ---------------------------------------------------------------- the copper
def rules(changed, tmp_path):
    path = tmp_path / "board.kicad_pcb"
    kicad.write(changed, path)
    return {v.rule for v in kicad.check(path)}


def test_a_missing_track_is_found(tmp_path):
    longest = max(board().tracks, key=lambda t: len(t.points))
    assert "unconnected_items" in rules(replace(board(), tracks=tuple(t for t in board().tracks if t is not longest)), tmp_path)


def test_a_stray_track_is_found(tmp_path):
    x, y = next(p for p in board().parts if p.ref == "key-leds-00").at
    stray = Track("row0", "B", 0.25, ((x - 9, y - 5), (x + 9, y - 5)))
    assert {"shorting_items", "tracks_crossing", "clearance"} & rules(replace(board(), tracks=(*board().tracks, stray)), tmp_path)


def test_a_strip_has_the_resistance_of_its_squares():
    strip = Sheet({"F": box(0, 0, 100, 1), "B": Polygon()}, ())
    found = ohms(strip, [(box(0, 0, 1, 1), "F")], [[(box(99, 0, 100, 1), "F")]], 0.1)
    assert found == pytest.approx([98 * SHEET_OHMS], rel=0.01)


def test_the_current_is_shared_and_goes_through_vias():
    two_faces = Sheet({"F": box(0, 0, 51, 1), "B": box(49, 0, 100, 1)}, (Point(50, 0.5),))
    source, ends = [(box(0, 0, 1, 1), "F")], [[(box(24, 0, 25, 1), "F")], [(box(99, 0, 100, 1), "B")]]
    near, far = ohms(two_faces, source, ends, 0.1)
    assert near == pytest.approx(23 * SHEET_OHMS, rel=0.02)
    assert far > near + 0.5 * 72 * SHEET_OHMS
    with pytest.raises(ValueError, match="doesn't reach"):
        ohms(replace(two_faces, through=()), source, ends, 0.1)


def test_a_thinner_supply_is_found():
    thin = replace(board(), tracks=tuple(replace(t, width=0.2) if t.net == "5V" else t for t in board().tracks))
    ground = [Area("GND", face, board().outline) for face in "FB"]
    assert copper.to_the_leds(thin, ground, "lhs") > copper.v.BOARD_OHMS[1] > copper.to_the_leds(board(), ground, "lhs")


def test_a_battery_track_that_is_too_thin_is_found():
    whole = board("wireless")
    thin = replace(whole, tracks=tuple(replace(t, width=0.15) if t.net in ("RAW", "BATTERY") else t for t in whole.tracks))
    ground = [Area("GND", face, thin.outline) for face in "FB"]
    assert copper.to_the_battery(thin, ground, "lhs") > copper.v.BATTERY_OHMS > copper.to_the_battery(whole, ground, "lhs")


@pytest.mark.parametrize(("ref", "build", "what"), [
    ("controller", "wireless", "controller"), ("battery-switch", "wireless", "battery switch"),
    ("battery-socket", "wireless", "battery socket"),
    ("reset-button", "wired", "reset button"), ("link-jack", "wired", "link jack's supply"),
])
def test_a_hole_too_narrow_for_its_pin_is_found(ref, build, what):
    def narrower(part):
        pads = tuple(replace(pad, drill=pad.drill and tuple(0.7 * way for way in pad.drill)) for pad in part.footprint.pads)
        return replace(part, footprint=replace(part.footprint, pads=pads)) if part.ref == ref else part
    assert {f"lhs: {what}", f"rhs: {what}"} <= failed(build, replace(board(build), parts=tuple(map(narrower, board(build).parts))))


def test_a_number_for_another_value_is_found():
    assert part_numbers({parts.LINK_RESISTOR, parts.LED_RESISTOR}).ok
    assert not part_numbers({replace(parts.LINK_RESISTOR, maker=parts.LED_RESISTOR.maker, lcsc=parts.LED_RESISTOR.lcsc)}).ok
    assert not part_numbers({parts.LINK_RESISTOR, replace(parts.LED_RESISTOR, lcsc=parts.LINK_RESISTOR.lcsc)}).ok


def test_a_wire_changes_face_through_a_via():
    tracks, vias = Wire("a", 0.2, ("F", (0, 0), (1, 0), "B", (1, 2), "F", (3, 2))).copper()
    assert [(t.face, t.points) for t in tracks] == [("F", ((0, 0), (1, 0))), ("B", ((1, 0), (1, 2))), ("F", ((1, 2), (3, 2)))]
    assert [via.at for via in vias] == [(1, 0), (1, 2)]
    assert all(isinstance(via, Via) for via in vias)


@pytest.mark.parametrize("ref", ["key-leds-00", "led-buffer", "module-connector", "link-fuse", "key-switches-00"])
def test_a_footprint_is_the_same_from_either_face(ref):
    """Every pad on one face has its mirror image on the other, of the same net: that makes the board reversible."""
    footprint = next(p.footprint for p in board().parts if p.ref == ref)
    pads = {(p.name, round(p.at[0], 3), round(p.at[1], 3), face) for p in footprint.pads for face in p.faces if p.name}
    assert pads == {(name, -x if ref not in ("link-fuse",) else x, y, {"F": "B", "B": "F"}[face]) for name, x, y, face in pads}


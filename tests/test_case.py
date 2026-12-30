"""The case's outlines and screws, and that its checks find what is wrong."""
import re
from dataclasses import replace

import pytest
from shapely import affinity
from shapely.geometry import Point, Polygon, box

from tuple_kb import registry
from tuple_kb.backends import cad
from tuple_kb.build import case
from tuple_kb.build.case import contents, files, outlines
from tuple_kb.build.case import sizes as s
from tuple_kb.build.case.sheet import PAGE, POINT, sheet, template
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.parts import M2_INSERT
from tuple_kb.core.resolver import resolve
from tuple_kb.core.solids import Cylinder, Prism, Solid, Step, Turned
from tuple_kb.verify import case as verify
from tuple_kb.verify.case import rests, stands


@pytest.fixture(scope="module")
def design():
    return resolve(registry.load_keyboards()["tuple58"], "wireless", registry.load_plugins())


def test_an_outline_is_moved_in():
    moved = outlines.inset(box(0, 0, 10, 20), 2)
    assert moved.equals(box(2, 2, 8, 18)) and len(moved.exterior.coords) == 5
    with pytest.raises(ValueError, match="folds over"):
        outlines.inset(box(0, 0, 10, 10).buffer(1), 3)


def test_the_frames_screws_clear_the_board_and_the_bevel(design):
    board, outer = lay_out(design).outline, outlines.outer(design)
    slope = s.BEVEL / (s.TOP - s.PLATE)
    for at in map(Point, case.screws(design)):
        assert board.distance(at) >= s.POST + s.PART_GAP - 0.05
        in_at_the_holes_end = (s.SEAM + s.INSERT_DEEP - s.PLATE) * slope
        assert outer.exterior.distance(at) - s.INSERT - in_at_the_holes_end >= 0.95


def test_a_12_mm_screw_holds_in_the_insert_and_stops_before_the_end():
    """Countersunk screws are measured with their head, which lies in the cone below HEAD_TOP. One may be longer than it should be, and
    its head flatter, and molten plastic fills some of the hole."""
    end = s.HEAD_TOP - (s.HEAD - s.SCREW) + 12.0
    assert s.SEAM + 3.0 <= end <= s.SEAM + s.INSERT_DEEP - 1.0


def test_foam_meets_bare_board(design):
    for foam in (Point(at).buffer(s.PILLAR) for at in design.keyboard.case.pillars):
        parts = [part.ref for part in lay_out(design).parts for body in part.bodies("down") if body.intersects(foam)]
        joints = [part.ref for part, pad, _ in lay_out(design).pads() if pad.drill and part.move(pad.shape()).intersects(foam)]
        assert parts == joints == [], foam.centroid
        assert lay_out(design).outline.contains(foam)


def test_the_inserts_to_buy_grip_their_holes(design):
    for item, radius in ((M2_INSERT, s.SMALL_INSERT), (next(i for i in case.hardware(design) if "M3 heat-set" in i.what), s.INSERT)):
        wide, long = (float(size) for size in re.findall(r"([\d.]+) mm", item.what))
        assert 0.3 <= wide - 2 * radius <= 0.5, item.what
        assert long == (s.SMALL_INSERT_LONG if item is M2_INSERT else s.INSERT_LONG)
    assert 2 * s.LID_INSERT_WAY >= 3.6 + 0.3    # the lid's insert goes down it


def test_the_lids_tabs_leave_the_frame_a_rim(design):
    top = outlines.inset(outlines.outer(design), s.BEVEL)
    for screw in design.keyboard.case.lid_screws:
        assert top.exterior.distance(Point(screw.at)) - s.LID_TAB >= 0.8, screw


def test_the_lids_screw_fills_its_insert_and_ends_above_the_parts(design):
    end = s.TOP - 6.0
    assert s.LID_INSERT_TOP - end >= 2.4
    assert s.LID_INSERT_TOP <= s.TOP - s.LID_TAB                # the tab's groove ends above the insert


def block(design, name, x0, y0, x1, y1, z0, z1):
    return cad.build(Solid(name, (Step("add", (Prism(box(x0, y0, x1, y1), z0, z1),)),), case.tent(design)))


def failed(checks):
    return {check.what.split(": ", 1)[1] for check in checks if not check.ok}


def test_whatever_is_in_the_way_is_found(design):
    tub, plate = block(design, "tub", 0, 0, 50, 50, -9, -5), block(design, "plate", 0, 0, 50, 50, 0, 5)
    good = {"tub": tub, "plate": plate}
    assert failed(verify.fits(good, {}, "lhs")) == set()
    assert failed(verify.fits(good, {"battery": block(design, "battery", 5, 5, 9, 9, -5.1, -4)}, "lhs")) == {"nothing overlaps"}
    low, high = ({"battery": block(design, "battery", 5, 5, 9, 9, *z)} for z in ((-2, -0.5), (5.5, 7)))
    assert failed(verify.fits(good, low, "lhs")) == {f"the plate is free to move down by {verify.MOVED:.2f} mm"}
    beside = {"battery": block(design, "battery", 50.3, 5, 52, 9, 1, 2)}
    assert failed(verify.fits(good, beside, "lhs")) == {f"the plate is free to move right by {verify.ASIDE:.2f} mm"}
    plug = {"link plug": block(design, "link plug", 5, 5, 9, 9, -4.8, -4)}
    assert failed(verify.fits(good | {"plate": block(design, "plate", 20, 0, 50, 50, 0, 5)}, plug, "lhs")) == {
        f"the plate is free to move down by {verify.MOVED:.2f} mm"}
    assert failed(verify.fits(good, high, "lhs")) == {f"the plate is free to move up by {verify.MOVED:.2f} mm"}
    roofed = cad.build(Solid("tub", (Step("add", (Prism(box(0, 0, 50, 50), -9, -5), Prism(box(0, 0, 50, 5), 8, 9))),), case.tent(design)))
    assert failed(verify.fits(good | {"tub": roofed}, {}, "lhs")) == {"the plate goes in with the board on it"}


BUILT = {}                              # what a test didn't change is there from the one before


def built(design, side="lhs", only=()):
    """In other processes, which give their memory back."""
    solids = {name: solid for name, solid in case.parts(design, side).items() if name in only or not only}
    new = [solid for solid in solids.values() if solid not in BUILT]
    BUILT.update(zip(new, cad.build_all(new), strict=True))
    return {name: BUILT[solid] for name, solid in solids.items()}


def alone(work, *given):
    """In a process of its own: two whole parts that are compared take up to 4 GB, which a test's own process would keep."""
    return cad.side_by_side(work, *([each] for each in given))[0]


def fits(bodies, inside):
    return next(verify.fits(bodies, inside, "lhs"))


def foam(bodies, tent, places):
    return list(rests.foam(bodies, tent, places, "lhs"))


def soft(tub, others, tent, places):
    return list(rests.sheet(tub, others, tent, places, "lhs"))


def together(bodies, tent):
    return list(verify._together(bodies, {}, tent, "lhs"))


def beside(design, name, x, y):
    """A keyboard whose case takes a part to be somewhere else than it is."""
    place = design.keyboard.places[name]
    elsewhere = {**design.keyboard.places, name: replace(place, x=place.x + x, y=place.y + y)}
    return replace(design, keyboard=replace(design.keyboard, places=elsewhere))


@pytest.mark.parametrize(("wrong", "reaches"), [
    ({"JACK_UP": s.JACK_UP + 3}, "link plug"), ({"HEADER": s.HEADER + 3}, "usb plug"), ({"HEADER": s.HEADER - 3}, "usb plug"),
    ({"FINGER": (6.0, 8.0)}, "fingertip"),
    (("link-jack", 0, 5), "link plug"), (("battery-switch", -8, 0), "switch's lever"), (("reset-button", 0, -6), "paper clip"),
])
def test_an_opening_in_the_wrong_place_is_found(design, monkeypatch, wrong, reaches):
    """What comes in from outside is placed by the parts on the board, so it doesn't move along with its opening."""
    what = {solid.name: cad.gather(solid) for solid in contents.from_outside(design)}
    if isinstance(wrong, dict):
        for size, value in wrong.items():
            monkeypatch.setattr(s, size, value)
    bodies = built(design if isinstance(wrong, dict) else beside(design, *wrong))
    found = alone(fits, bodies, {reaches: what[reaches]})
    assert not found.ok and reaches in found.found


def test_what_has_to_touch_does(design, monkeypatch):
    tent, bodies = case.tent(design), built(design)
    assert not failed(alone(foam, bodies, tent, rests.places(design)))
    gone = Prism(box(-200, -200, outlines.inside(design).bounds[0] + 6, 200), -20, 5)
    (tub,) = cad.build_all([case.parts(design, "lhs")["tub"].cut(gone)])
    cut = bodies | {"tub": tub}
    assert failed(alone(foam, cut, tent, rests.places(design))) == {"foam between plate and tub is squeezed"}
    monkeypatch.setattr(s, "PAD", 3.0)                              # as thick as the tape: nothing presses it
    assert len(failed(alone(foam, built(design), tent, rests.places(design)))) == 4
    monkeypatch.undo()
    monkeypatch.setattr(s, "LIP_GAP", 0.0)
    assert "the frame lies in the tub with 0.15 mm to spare" in failed(alone(together, built(design), tent))


def test_a_wall_that_is_too_thin_is_found(design, monkeypatch):
    assert verify.walls(design).ok and len(outlines.outer(design).exterior.coords) < 30
    monkeypatch.setattr(s, "WALL", 2.5)
    assert not verify.walls(design).ok


def test_foam_that_doesnt_fit_under_the_keys_is_found(design, monkeypatch):
    lies, fills, under = ("nothing else is where the soft foam lies", "the soft foam fills the room under the keys",
                          "there is soft foam under every key")
    places, tub, tent = rests.places(design), built(design, only=["tub"])["tub"], case.tent(design)
    assert not failed(alone(soft, tub, {}, tent, places))
    assert lies in failed(alone(soft, tub, {}, tent, replace(places, sheet=affinity.translate(places.sheet, -4, 0))))
    assert failed(alone(soft, tub, {}, tent, replace(places, sheet=box(0, -20, 60, 10)))) == {under}
    over_the_notch = places.sheet.union(box(90, -42, 103.5, -20))
    assert failed(alone(soft, tub, {}, tent, replace(places, sheet=over_the_notch))) == {"the soft foam has floor under it"}
    for thick in (4.0, 8.0):
        assert failed(alone(soft, tub, {}, tent, replace(places, thick=thick))) >= {fills}
    with monkeypatch.context() as deeper:
        deeper.setattr(s, "NOTCH", (9.0, 24.0))
        assert not failed(alone(soft, built(design, only=["tub"])["tub"], {}, tent, rests.places(design)))
    monkeypatch.setattr(s, "UNDER_KEYS", 5.0)
    assert fills in failed(alone(soft, built(design, only=["tub"])["tub"], {}, tent, places))


def test_the_trackballs_cable_folds_away_beside_the_foam(monkeypatch):
    trackball = resolve(registry.load_keyboards()["tuple58"], "wireless-trackball", registry.load_plugins())
    tub, tent = built(trackball, only=["tub"])["tub"], case.tent(trackball)
    cable = {solid.name: cad.gather(solid) for solid in contents.modules(trackball, "rhs") if solid.name == "cable"}
    assert cable and not failed(alone(soft, tub, cable, tent, rests.places(trackball)))
    monkeypatch.setattr(s, "NOTCH", (0.0, 24.0))
    whole = built(trackball, only=["tub"])["tub"]
    assert failed(alone(soft, whole, cable, tent, rests.places(trackball))) == {"nothing else is where the soft foam lies"}


def test_the_page_to_cut_the_foam_by_has_its_real_size(design):
    page = template(design).decode("ascii")
    cut = next(line for line in page.splitlines() if line.endswith(" s"))
    at = [(float(x) / POINT, float(y) / POINT) for x, y in re.findall(r"([\d.]+) ([\d.]+) [ml]", cut)]
    assert Polygon(at).area == pytest.approx(sheet(design).area, rel=1e-3)
    assert all(5 <= x <= PAGE[0] - 5 and 35 <= y <= PAGE[1] - 5 for x, y in at)
    where = int(page.split("startxref\n")[1].split()[0])
    assert page[where:].startswith("xref") and all(page[int(place):].startswith(f"{i} 0 obj")
                                                   for i, place in enumerate(re.findall(r"(\d{10}) 00000 n", page), 1))


def test_a_thread_goes_under_the_battery(design):
    """Through its tape, from one side of its frame to the other."""
    x, y = design.keyboard.case.battery
    out = design.keyboard.case.plate_ends - 7                       # into the notch of the floor under the keys, to come up from there
    thread = Solid("thread", (Step("add", (Prism(box(out, y - 8, x + 20, y + 8), -s.DEEP, 0, floor=s.FLOOR + 1.0),)),
                              Step("cut", (Prism(box(-200, -200, 200, 200), -s.DEEP, 0, floor=s.FLOOR + 0.01),))), case.tent(design))
    assert alone(cad.overlap, cad.build(thread), built(design, only=["tub"])["tub"]) < 0.01


def test_posts_that_end_too_high_are_found(monkeypatch):
    trackball = resolve(registry.load_keyboards()["tuple58"], "wireless-trackball", registry.load_plugins())
    lid, rings = built(trackball, "rhs", ["lid"])["lid"], rests.rings(trackball, "rhs")
    assert not failed(rests.posts(lid, rings, "rhs"))
    monkeypatch.setattr(rests, "OVER", rests.OVER - 1.5)            # the board that much lower than the posts end
    assert failed(rests.posts(lid, rests.rings(trackball, "rhs"), "rhs"))


def test_what_cant_be_printed_is_found(design):
    lying = {"lid": block(design, "lid", 0, 0, 20, 20, 9, 11)}
    assert failed(verify.printed(lying, case.tent(design), "lhs")) == set()
    table = Solid("lid", (Step("add", (Prism(box(0, 0, 20, 20), 5, 7), Prism(box(8, 8, 12, 12), 6, 11))),), case.tent(design))
    assert failed(verify.printed({"lid": cad.build(table)}, case.tent(design), "lhs")) == {
        "lid prints without supports", "nothing of lid starts in the air"}
    two = Solid("lid", (Step("add", (Prism(box(0, 0, 5, 5), 9, 11), Prism(box(8, 8, 12, 12), 9, 11))),), case.tent(design))
    assert failed(verify.printed({"lid": cad.build(two)}, case.tent(design), "lhs")) == {"lid is one whole piece"}


def test_a_shelf_that_reaches_out_too_far_is_found(design):
    """Narrow, but only its short side has something below it, like the lid's screw posts at first."""
    for far, good in ((0.4, True), (2.0, False)):
        shapes = (Prism(box(0, 0, 20, 20), 9, 11), Prism(box(20 - 1, 8, 20 + far, 9), 6, 9))
        lying = {"lid": cad.build(Solid("lid", (Step("add", shapes),), case.tent(design)))}
        assert (failed(verify.printed(lying, case.tent(design), "lhs")) == set()) == good


def test_an_insert_without_plastic_round_it_is_found(design):
    for deep, good in ((3.5, True), (2.0, False)):
        body = cad.build(Solid("plate", (Step("add", (Prism(box(0, 0, 20, 20), 0, deep),)),), case.tent(design))
                         .cut(Cylinder((10, 10), 1.6, -1, 5)))
        assert verify.held({"plate": body}, {"plate": [Cylinder((10, 10), 1.6, 0, 3)]}, case.tent(design), "lhs").ok == good


@pytest.mark.parametrize("module, part, change", [
    ("dial-as5600", "dial", lambda plugin: moved(plugin, "dial", -1.5)),                        # into the lid
    ("dial-as5600", "dial-axle", lambda plugin: moved(plugin, "dial-axle", 1.0)),               # into the dial
    ("own-controller", "bezel", lambda plugin: moved(plugin, "bezel", -0.5)),                   # into the lid, and onto the glass
    ("own-controller", "bezel", lambda plugin: replace(plugin, body=replace(plugin.body, fills=(*plugin.body.fills, *(
        Cylinder(hole.at, 1.0, -2.0, 3.3) for hole in plugin.body.prints["bezel"].inserts))))),  # screws of 5 mm in holes for 4
])
def test_a_modules_own_part_that_doesnt_fit_is_found(module, part, change):
    plugins = registry.load_plugins()
    keyboard, build = registry.load_keyboards()["tuple58"].with_modules("wired", {"lhs": module, "rhs": "knob-ec11"})
    for planted in (False, True):
        design = resolve(keyboard, build, plugins | ({module: change(plugins[module])} if planted else {}))
        found = verify._fits(built(design, only=["lid", "frame", "tub"]), contents.modules(design, "lhs"), "lhs",
                             (module, f"{module}-{part}"))
        (apart,) = (one for one in found if one.what.endswith("nothing overlaps"))
        assert apart.ok != planted and (f"{module}-{part}" in apart.found) == planted, apart.found


def moved(plugin, name, up):
    part = plugin.body.prints[name]
    steps = tuple(replace(step, shapes=tuple(replace(shape, at=(*shape.at[:2], shape.at[2] + up)) if isinstance(shape, Turned)
                                             else replace(shape, z0=shape.z0 + up, z1=shape.z1 + up) for shape in step.shapes))
                  for step in part.steps)
    return replace(plugin, body=replace(plugin.body, prints={**plugin.body.prints, name: replace(part, steps=steps)}))


@pytest.mark.parametrize("module", ["knob-ec11", "knob-oled"])
def test_a_knob_only_touches_its_shaft_with_its_ribs(module):
    """They press 0.1 mm into it, as they shall, and are left out where everything else has to be apart."""
    keyboard, build = registry.load_keyboards()["tuple58"].with_modules("wired", {"lhs": module, "rhs": "dial-as5600"})
    design = resolve(keyboard, build, registry.load_plugins())
    inside = {solid.name: solid for solid in contents.modules(design, "lhs")}
    encoder, bare = cad.gather(inside[module]), cad.build(inside[f"{module}-knob"])
    whole = cad.build(case.prints(design, "lhs")[f"{module}-knob"][0])
    assert cad.overlap(encoder, bare) < 0.01 < 0.3 < cad.overlap(encoder, whole) < 1.5


def test_the_inserts_of_a_modules_own_part_are_checked_too():
    keyboard, build = registry.load_keyboards()["tuple58"].with_modules("wired", {"lhs": "own-controller", "rhs": "knob-ec11"})
    design = resolve(keyboard, build, registry.load_plugins())
    holes = {"own-controller-bezel": case.inserts(design, "lhs")["own-controller-bezel"]}
    bezel = cad.build(case.prints(design, "lhs")["own-controller-bezel"][0])
    assert len(holes["own-controller-bezel"]) == 4 and verify.held({"own-controller-bezel": bezel}, holes, case.tent(design), "lhs").ok
    lower = Prism(box(-300, -300, 300, 300), s.TOP - 1, s.TOP + 1.0)
    thinner = bezel.cut(cad.build(Solid("off", (Step("add", (lower,)),), case.tent(design))))
    assert not verify.held({"own-controller-bezel": thinner}, holes, case.tent(design), "lhs").ok


def test_feet_that_let_it_tip_are_found(design):
    """The corners look right for four feet, but then the long thumb key hangs out past them."""
    square, middle = [(0, 0), (0, 100), (100, 100), (100, 0)], [(400.0, 50, 50)]
    for y, good in ((-19, True), (-21, False)):                     # 3.92 N, 50 mm inside the edge
        assert stands.firm(square, middle, [(50, y, 40)]).ok == good
    assert not stands.firm(square, [(400.0, 50, 101)], [(50, 50, 40)]).ok
    keyboard = design.keyboard
    for feet, good in ((keyboard.case.feet, True), (((-19.0, -56.0),), False), ((case.screws(design)[0],), False)):
        changed = replace(design, keyboard=replace(keyboard, case=replace(keyboard.case, feet=feet)))
        assert stands.room_for_feet(changed).ok == good


def test_a_lid_that_sits_too_tight_is_found(design):
    lid = block(design, "lid", 0, 0, 20, 20, 9, 11)
    for gap, good in ((0.2, True), (0.1, False)):
        assert verify.seated(lid, block(design, "frame", 20 + gap, 0, 30, 20, 5, 11), "lhs").ok == good


def test_a_part_that_is_too_tall_for_the_case_is_found(design):
    """The battery socket on the upper face, where it was first."""
    half = design.halves["lhs"]
    tall = replace(half, parts={**half.parts, "battery-switch": replace(half.parts["battery-switch"], height=10.5)})
    lid = built(design, only=["lid"])["lid"]
    for changed, clear in ((half, True), (tall, False)):
        board = cad.gather(contents.half_board(replace(design, halves={**design.halves, "lhs": changed}), "lhs"))
        assert (alone(cad.overlap, board, lid) < verify.SHARED) == clear


@pytest.mark.parametrize("size, wrong, part, content", (
    ("SWITCH", 13.0, "plate", "switches"),
    ("SCREW", 1.3, "tub", "frame's screws"),
    ("LID_SCREW", 0.8, "lid", "lid's screws"),
    ("SMALL_INSERT", 0.9, "frame", "lid's screws"),
    ("SMALL_INSERT_DEEP", 2.5, "plate", "half board"),
))
def test_a_hole_that_its_screw_or_switch_doesnt_fit_is_found(design, monkeypatch, size, wrong, part, content):
    def shared():
        inside = next(solid for solid in contents.of(design, "lhs") if solid.name == content)
        return alone(cad.overlap, built(design, only=[part])[part], cad.gather(inside))
    assert shared() < verify.SHARED
    monkeypatch.setattr(s, size, wrong)
    assert shared() > verify.SHARED


def test_two_layers_of_tape_under_the_battery_would_be_too_much(monkeypatch):
    """The trackball's board is above it."""
    trackball = resolve(registry.load_keyboards()["tuple58"], "wireless-trackball", registry.load_plugins())
    (sensor,) = (cad.gather(solid) for solid in contents.modules(trackball, "rhs") if solid.name == "trackball-34")
    assert cad.overlap(cad.gather(contents.battery(trackball)), sensor) < verify.SHARED
    monkeypatch.setattr(contents, "BATTERY", contents.BATTERY + 1.0)
    assert cad.overlap(cad.gather(contents.battery(trackball)), sensor) > verify.SHARED


def test_a_module_that_nearly_touches_the_frame_is_found(design):
    away, pad = block(design, "tub", 90, 90, 99, 99, 0, 1), {"pad": block(design, "pad", 0, 0, 20, 20, 5, 8)}
    for gap, good in ((0.5, True), (0.3, False)):
        around = {"tub": away, "frame": block(design, "frame", 20 + gap, 0, 30, 20, 5, 11)}
        assert (failed(verify.fits(around, pad, "rhs", ["pad"])) == set()) == good


def test_a_seam_without_room_for_the_first_layers_is_found(design):
    lid = block(design, "lid", 0, 0, 20, 20, 10.9, 11)
    for gap, good in ((0.5, True), (0.2, False)):
        (check,) = verify._seam(lid, block(design, "frame", 20 + gap, 0, 30, 20, 10.9, 11), "lhs")
        assert check.ok == good


def test_the_files_lie_on_the_bed(design, tmp_path):
    other = resolve(design.keyboard, "wired-trackball", registry.load_plugins())
    written = files.files([design, other], tmp_path)
    case_parts = {f"{side}-{part}" for side in ("lhs", "rhs") for part in ("tub", "plate", "frame")}
    lids = {"lhs-lid-knob-ec11", "rhs-lid-trackpad-tps43", "rhs-lid-trackball-34"}
    own = {f"rhs-trackball-34-{part}" for part in ("bearing", "bearing-for-2mm-ball", "bearing-gauge", "carrying-ring",
                                                     "cup-to-try")} | {"lhs-knob-ec11-knob"}
    assert {file.name for file in written} == {f"tuple58-{part}.{kind}" for part in case_parts | lids | own
                                                 for kind in ("stl", "step")} | {"tuple58-foam.pdf"}
    assert len(written) == len({*written}) and all(file.stat().st_size > 10_000 for file in written if file.suffix != ".pdf")
    for side in ("lhs", "rhs"):
        size = cad.size_of(tmp_path / f"tuple58-{side}-tub.step")
        assert size[2][0] == pytest.approx(0, abs=1e-3)
        assert size[0][1] - size[0][0] == pytest.approx(181.6, abs=1.5)

"""KiCad 10: a board file from our own board model, and its design rule check.

Nothing outside this folder may import `pcbnew`. KiCad counts in nanometres with y down, the board model in mm with y up.
"""
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pcbnew
from shapely.geometry import Polygon

from tuple_kb.core.board import XY, Area, Board, Footprint, Hole, Pad, Placed, Text, Via

CLEARANCE, TRACK = 0.2, 0.25            # mm: between nets, and the usual track
LAYER = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
PRINT = {"F": pcbnew.F_SilkS, "B": pcbnew.B_SilkS}
BARE = {"F": (pcbnew.F_Cu, pcbnew.F_Mask), "B": (pcbnew.B_Cu, pcbnew.B_Mask)}
MASK = {"F": (pcbnew.F_Mask, pcbnew.F_Paste), "B": (pcbnew.B_Mask, pcbnew.B_Paste)}


NOT_OURS = {"lib_footprint_issues"}             # the footprints come from the code, not from a KiCad library


@dataclass(frozen=True)
class Violation:
    rule: str
    text: str
    items: tuple[str, ...]
    at: XY                                      # the first item's place, in the board model's frame


def _mm(value: float) -> int:
    return pcbnew.FromMM(float(value))


def _at(point) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(_mm(point[0]), _mm(-point[1]))


def _angle(degrees: float) -> pcbnew.EDA_ANGLE:
    return pcbnew.EDA_ANGLE(float(degrees), pcbnew.DEGREES_T)


def write(board: Board, path: Path) -> None:
    out = pcbnew.NewBoard(str(path))
    pcbnew.KIID.SeedGenerator(1)                # KiCad orders what it writes by these ids, so the same ones give the same files
    _rules(out)
    nets = _nets(out, board)
    for ring in (board.outline.exterior, *board.outline.interiors):
        _edge(out, list(ring.coords))
    for part in board.parts:
        out.Add(_footprint(out, part, nets))
        for face, line in part.footprint.marks:
            _print(out, face, [part.point(p) for p in line])
    for i, hole in enumerate(board.holes):
        out.Add(_footprint(out, Placed(f"hole-{i}", Footprint("hole", (), (hole,)), (0.0, 0.0), 0.0, {}), nets))
    for track in board.tracks:
        for start, end in zip(track.points, track.points[1:], strict=False):
            item = pcbnew.PCB_TRACK(out)
            item.SetStart(_at(start))
            item.SetEnd(_at(end))
            item.SetWidth(_mm(track.width))
            item.SetLayer(LAYER[track.face])
            item.SetNet(nets[track.net])
            out.Add(item)
    for via in board.vias:
        out.Add(_via(out, via, nets))
    for area in board.areas:
        out.Add(_zone(out, area, nets))
    for text in board.texts:
        for layer in BARE[text.face] if text.bare else (PRINT[text.face],):
            out.Add(_text(out, text, layer))
    for drawing in board.drawings:
        for start, end in drawing.placed():
            line = pcbnew.PCB_SHAPE(out, pcbnew.SHAPE_T_SEGMENT)
            line.SetStart(_at(start))
            line.SetEnd(_at(end))
            line.SetWidth(_mm(drawing.width))
            line.SetLayer(PRINT[drawing.face])
            out.Add(line)
    pcbnew.SaveBoard(str(path), out)
    out = pcbnew.LoadBoard(str(path))           # a pour is only cut around holes and other nets on a board read from a file
    pcbnew.ZONE_FILLER(out).Fill(out.Zones())
    pcbnew.SaveBoard(str(path), out)


def check(path: Path) -> list[Violation]:
    """KiCad's design rule check, unconnected copper included."""
    report = path.with_suffix(".drc.json")
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "--output", report, path],
                   check=True, capture_output=True, text=True)
    found = json.loads(report.read_text())
    return [Violation(v["type"], v["description"], tuple(item["description"] for item in v["items"]),
                      (v["items"][0]["pos"]["x"], -v["items"][0]["pos"]["y"]))
            for v in (*found["violations"], *found["unconnected_items"]) if v["type"] not in NOT_OURS]


def crowded_prints(path: Path, to_pad: float, to_via: float) -> list[str]:
    """Prints nearer than that to a pad, a hole, an edge or a via, or off the board, by their real strokes. KiCad's own rules let one
    cross a covered via, and lie in a cutout."""
    board, found = pcbnew.LoadBoard(str(path)), set()
    parts = list(board.GetFootprints())
    vias = [item for item in board.GetTracks() if isinstance(item, pcbnew.PCB_VIA)]
    items = [*board.GetDrawings(), *(item for part in parts for item in part.GraphicalItems())]
    inside = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(inside, False)
    edges = [("an edge", item.GetEffectiveShape(pcbnew.Edge_Cuts), to_pad, item.GetCenter())
             for item in items if item.GetLayer() == pcbnew.Edge_Cuts]
    for face, layer in PRINT.items():
        copper = LAYER[face]
        near = [*edges, *(("a via", via.GetEffectiveShape(copper), to_via, via.GetPosition()) for via in vias)]
        for part in parts:
            for pad in part.Pads():
                if pad.IsOnLayer(copper) or pad.GetDrillSize().x:
                    shape = pad.GetEffectiveShape(copper) if pad.IsOnLayer(copper) else pad.GetEffectiveHoleShape()
                    near.append((part.GetReference(), shape, to_pad, pad.GetPosition()))
        for item in items:
            if item.GetLayer() == layer:
                stroke = item.GetEffectiveShape(layer)
                name = item.GetText() if isinstance(item, pcbnew.PCB_TEXT) else "a line"
                found |= {f"{name} at {what} ({pcbnew.ToMM(at.x):.1f}, {-pcbnew.ToMM(at.y):.1f}), face {face}"
                          for what, shape, room, at in near if stroke.Collide(shape, _mm(room))}
                if not inside.Contains(item.GetCenter()):
                    found.add(f"{name} off the board, face {face}")
    return sorted(found)


def plot(path: Path, folder: Path) -> None:
    """Gerber files of every layer that is made, and drill files with the plated holes apart from the others."""
    layers = ",".join(f"{face}.{kind}" for kind in ("Cu", "Mask", "Paste", "Silkscreen") for face in "FB")
    for what in (("gerbers", "--layers", f"{layers},Edge.Cuts", "--subtract-soldermask"),
                 ("drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm")):
        subprocess.run(["kicad-cli", "pcb", "export", *what, "--output", f"{folder}/", path], check=True, capture_output=True, text=True)


def picture(path: Path, face: str, file: Path, zoom: float = 1.0) -> None:
    side = {"F": "top", "B": "bottom"}[face]
    subprocess.run(["kicad-cli", "pcb", "render", "--side", side, "--background", "transparent", "--width", "1600", "--height", "1300",
                    "--zoom", f"{1.15 * zoom:.3f}", "--output", file, path], check=True, capture_output=True, text=True)


def poured(path: Path) -> list[Area]:
    """The pours of a written board, as KiCad filled them: cut around everything of another net, loose islands left out."""
    found = []
    for zone in pcbnew.LoadBoard(str(path)).Zones():
        if zone.GetIsRuleArea():
            continue
        for face, layer in LAYER.items():
            if zone.IsOnLayer(layer):
                shapes = zone.GetFilledPolysList(layer)
                for i in range(shapes.OutlineCount()):
                    holes = [_points(shapes.Hole(i, k)) for k in range(shapes.HoleCount(i))]
                    found.append(Area(zone.GetNetname(), face, Polygon(_points(shapes.Outline(i)), holes).buffer(0)))
    return found


def _points(line) -> list[XY]:
    return [(pcbnew.ToMM(line.CPoint(i).x), -pcbnew.ToMM(line.CPoint(i).y)) for i in range(line.PointCount())]


def _rules(out) -> None:
    settings = out.GetDesignSettings()
    settings.m_MinClearance = _mm(0.13)         # between the USB-C jack's pads; everything else keeps CLEARANCE
    settings.m_TrackMinWidth = _mm(0.15)
    settings.m_CopperEdgeClearance = _mm(0.25)  # the LEDs' pads to their cutouts
    settings.m_HoleClearance = _mm(0.2)
    settings.m_HoleToHoleMin = _mm(0.25)
    settings.m_ViasMinSize = _mm(0.5)
    settings.m_MinThroughDrill = _mm(0.3)
    settings.m_MinSilkTextHeight = _mm(1.0)     # JLCPCB's smallest print that stays readable
    settings.m_MinSilkTextThickness = _mm(0.15)
    usual = settings.m_NetSettings.GetDefaultNetclass()
    usual.SetClearance(_mm(CLEARANCE))
    usual.SetTrackWidth(_mm(TRACK))
    usual.SetViaDiameter(_mm(0.6))
    usual.SetViaDrill(_mm(0.3))


def _nets(out, board: Board) -> dict[str, pcbnew.NETINFO_ITEM]:
    laid = {str(copper.net) for copper in (*board.tracks, *board.vias, *board.areas) if copper.net}
    names = sorted(laid | {str(net) for _, _, net in board.pads() if net})
    nets = {}
    for name in names:
        nets[name] = pcbnew.NETINFO_ITEM(out, name)
        out.Add(nets[name])
    return nets


def _edge(out, points) -> None:
    shape = pcbnew.PCB_SHAPE(out, pcbnew.SHAPE_T_POLY)
    shape.SetPolyPoints([_at(p) for p in points[:-1]])
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetWidth(_mm(0.1))
    shape.SetFilled(False)
    out.Add(shape)


def _print(out, face: str, points: list[XY]) -> None:
    for start, end in zip(points, points[1:], strict=False):
        line = pcbnew.PCB_SHAPE(out, pcbnew.SHAPE_T_SEGMENT)
        line.SetStart(_at(start))
        line.SetEnd(_at(end))
        line.SetLayer(PRINT[face])
        line.SetWidth(_mm(0.2))
        out.Add(line)


def _footprint(out, part: Placed, nets):
    fp = pcbnew.FOOTPRINT(out)
    fp.SetReference(part.ref)
    fp.SetFPID(pcbnew.LIB_ID("tuple", part.footprint.id))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetPosition(_at(part.at))
    if part.footprint.clearance:
        fp.SetLocalClearance(_mm(part.footprint.clearance))
    for number, pad in enumerate(part.footprint.pads):
        fp.Add(_pad(fp, part, pad, number, nets))
    for hole in part.footprint.holes:
        if hole.corner is None:
            fp.Add(_hole(fp, part, hole))
        else:
            _edge(out, list(part.move(hole.shape()).exterior.coords))
    return fp


def _pad(fp, part: Placed, pad: Pad, number: int, nets):
    item = pcbnew.PAD(fp)
    item.SetNumber(pad.name or f"free{number}")
    item.SetShape(pcbnew.PAD_SHAPE_OVAL if pad.round else pcbnew.PAD_SHAPE_RECTANGLE)
    item.SetSize(pcbnew.VECTOR2I(_mm(pad.size[0]), _mm(pad.size[1])))
    if pad.drill:
        item.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        item.SetLayerSet(pcbnew.PAD.PTHMask())
        _drill(item, pad.drill)
    else:
        item.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        layers = pcbnew.LSET()
        mask, paste = MASK[pad.faces]
        for layer in (LAYER[pad.faces], mask, *((paste,) if pad.paste else ())):
            layers.AddLayer(layer)
        item.SetLayerSet(layers)
    item.SetPosition(_at(part.point(pad.at)))
    item.SetOrientation(_angle(part.turn))
    net = part.nets.get(pad.name)
    if net:
        item.SetNet(nets[str(net)])
    return item


def _hole(fp, part: Placed, hole: Hole):
    item = pcbnew.PAD(fp)
    item.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    item.SetShape(pcbnew.PAD_SHAPE_OVAL)
    item.SetSize(pcbnew.VECTOR2I(_mm(hole.size[0]), _mm(hole.size[1])))
    _drill(item, hole.size)
    item.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
    item.SetPosition(_at(part.point(hole.at)))
    item.SetOrientation(_angle(part.turn + hole.turn))
    return item


def _drill(item, size) -> None:
    item.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE if size[0] == size[1] else pcbnew.PAD_DRILL_SHAPE_OBLONG)
    item.SetDrillSize(pcbnew.VECTOR2I(_mm(size[0]), _mm(size[1])))


def _via(out, via: Via, nets):
    item = pcbnew.PCB_VIA(out)
    item.SetPosition(_at(via.at))
    item.SetWidth(_mm(via.size))
    item.SetDrill(_mm(via.drill))
    item.SetNet(nets[via.net])
    return item


def _text(out, text: Text, layer: int):
    item = pcbnew.PCB_TEXT(out)
    item.SetText(text.text)
    item.SetPosition(_at(text.at))
    item.SetLayer(layer)
    item.SetMirrored(text.face == "B")
    item.SetTextAngle(_angle(text.turn))
    item.SetTextSize(pcbnew.VECTOR2I(_mm(text.size), _mm(text.size)))
    item.SetTextThickness(_mm(text.size * 0.18))
    return item


def _zone(out, area: Area, nets):
    zone = pcbnew.ZONE(out)
    layers = pcbnew.LSET()
    for face in area.faces:
        layers.AddLayer(LAYER[face])
    zone.SetLayerSet(layers)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in _ring(area.shape):
        outline.Append(_mm(x), _mm(-y))
    if area.net is None:
        zone.SetIsRuleArea(True)
        zone.SetDoNotAllowZoneFills(True)
        zone.SetDoNotAllowTracks(not area.tracks)
        zone.SetDoNotAllowVias(True)
        zone.SetDoNotAllowPads(False)
        zone.SetDoNotAllowFootprints(False)
    else:
        zone.SetNet(nets[area.net])
        zone.SetLocalClearance(_mm(CLEARANCE))
        zone.SetMinThickness(_mm(0.2))
        zone.SetThermalReliefGap(_mm(0.25))
        zone.SetThermalReliefSpokeWidth(_mm(0.35))
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    return zone


def _ring(shape: Polygon) -> list:
    return list(shape.exterior.coords)[:-1]

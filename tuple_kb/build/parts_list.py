"""What to buy for one keyboard, counted from its design: the parts on its boards, its case's screws, and the rest."""
import csv
import io
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from tuple_kb.build.case import hardware
from tuple_kb.build.half_board import lay_out
from tuple_kb.core.parts import Item, Part
from tuple_kb.core.resolver import Design

SECTIONS = ("Boards", "Half boards", "Modules", "Case", "The rest")
Row = tuple[str, str, str, str]                 # section, what, the maker's number, LCSC's


def count(design: Design) -> Counter[Row]:
    """For both halves together."""
    out: Counter[Row] = Counter()
    out[_row("Boards", Item(f"half board, 1.6 mm: `{design.keyboard.id}-half-board-gerbers.zip`"))] = 2
    keys = design.keyboard.keys
    for half in design.halves.values():
        for placed in lay_out(design).parts:
            if (part := part_of(half.parts, placed.ref)) and part.bought:
                out[_row("Half boards", part)] += 1
        for module in half.modules.values():
            if module.carrier:
                out[_row("Boards", Item(f"{module.title}, its board, 1.6 mm: `{module.id}-gerbers.zip`"))] += 1
                for place in module.carrier.parts.values():
                    out[_row("Modules", place.part)] += place.part.bought
            for item in module.items:
                out[_row("Modules", item)] += item.count
        for plugin in half.plugins:
            if plugin.id not in {module.id for module in half.modules.values()}:
                for item in plugin.items:
                    out[_row("The rest", item)] += item.count * {"half": 1, "key": len(keys), "keyboard": 0.5}[item.per]
        for key in keys:
            size = max(key.w, key.h)
            out[_row("The rest", Item(f"{size:g}u keycap for MX"))] += 1
        for item in hardware(design):
            out[_row("Case", item)] += item.count
    return Counter({row: int(n) for row, n in out.items() if n})


def part_of(parts: Mapping[str, Part], ref: str) -> Part | None:
    """What this build has at a place on the half board. A key's part is named once for all keys; its place ends in row and column."""
    return parts.get(ref) or parts.get(ref.rsplit("-", 1)[0])


def _modules(design: Design) -> tuple[str, ...]:
    return tuple(f"{side} {module.id}" for side, half in design.halves.items() for module in half.modules.values())


def _instead(designs: Sequence[Design], same: Sequence[Design]) -> list[str]:
    """What these builds need more and less than those that differ from them in their modules only."""
    changes = []
    for design in designs:
        build = design.keyboard.builds[design.build]
        like = next(one for one in same if replace(design.keyboard.builds[one.build], modules=build.modules) == build)
        more, less = count(design), count(like)
        changes.append({row: more[row] - less[row] for row in (*more, *less) if more[row] != less[row]})
    if any(change != changes[0] for change in changes):
        raise ValueError(f"the builds {', '.join(design.build for design in designs)} don't all change the same parts")
    builds = [f"`{design.build}`" for design in designs]
    out = [f"## {', '.join(builds[:-1])} and {builds[-1]}" if len(builds) > 1 else f"## {builds[0]}", "",
           "As above, with these more or fewer:", "", "| | | maker's number | LCSC |", "|---|---|---|---|"]
    for (_, what, maker, lcsc), n in sorted(changes[0].items(), key=lambda change: change[1] < 0):
        out.append(f"| {what} | {n:+d} | {maker} | {_link(lcsc)} |".replace("| -", "| −"))
    return [*out, ""]


def _link(lcsc: str) -> str:
    return f"[{lcsc}](https://www.lcsc.com/product-detail/{lcsc}.html)" if lcsc else ""


def _row(section: str, thing: Part | Item) -> Row:
    return section, thing.title if isinstance(thing, Part) else thing.what, thing.maker, thing.lcsc


def files(designs: Sequence[Design], folder: Path) -> list[Path]:
    """A page for all the builds together, and for each a table to upload to a shop's cart."""
    folder.mkdir(parents=True, exist_ok=True)
    out = [folder / "parts.md"]
    out[0].write_text(page(designs))
    for design in designs:
        out.append(folder / f"{design.build}-parts.csv")
        out[-1].write_text(cart(design))
    return out


def cart(design: Design) -> str:
    text = io.StringIO()
    table = csv.writer(text, lineterminator="\n")
    table.writerow(("Quantity", "LCSC Part Number", "Manufacturer Part Number", "Description"))
    bought: dict[tuple[str, str], list] = {}        # one line for each part, also if it is in more than one section
    for (_, what, maker, lcsc), n in count(design).items():
        if maker or lcsc:
            bought.setdefault((lcsc, maker), [0, lcsc, maker, what])[0] += n
    table.writerows(bought.values())
    return text.getvalue()


def page(designs: Sequence[Design]) -> str:
    """The builds with the first one's modules side by side, and after that what is different with other modules."""
    keyboard = designs[0].keyboard
    same = [design for design in designs if _modules(design) == _modules(designs[0])]
    counts = {design.build: count(design) for design in same}
    out = [f"# {keyboard.title}: parts", "",
           f"[Home](../../README.md) › Keyboards › [{keyboard.title}](README.md) › Parts", "",
           "For both halves, by build. Written by `python3 -m tuple_kb parts`, which counts them from the design; it also writes a "
           "table for each build to upload to a shop's cart. [Ordering](../../docs/ordering.md) says what to look out for.", ""]
    for section in SECTIONS:
        rows = dict.fromkeys(row for some in counts.values() for row in some if row[0] == section)
        out += [f"## {section}", "", f"| | {' | '.join(f'`{build}`' for build in counts)} | maker's number | LCSC |",
                f"|---|{'---|' * (len(counts) + 2)}"]
        for row in rows:
            _, what, maker, lcsc = row
            numbers = " | ".join(str(some[row] or "") for some in counts.values())
            out.append(f"| {what} | {numbers} | {maker} | {_link(lcsc)} |")
        out.append("")
    others: dict[tuple, list[Design]] = {}
    for design in designs:
        if design not in same:
            others.setdefault(_modules(design), []).append(design)
    for some in others.values():
        out += _instead(some, same)
    return "\n".join(out[:-1]) + "\n"

"""What to buy for one keyboard, counted from its design: the parts on its boards, its case's screws, and the rest."""
import csv
import io
from collections import Counter
from collections.abc import Mapping, Sequence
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
    table.writerows((n, lcsc, maker, what) for (_, what, maker, lcsc), n in count(design).items() if maker or lcsc)
    return text.getvalue()


def page(designs: Sequence[Design]) -> str:
    counts, keyboard = {design.build: count(design) for design in designs}, designs[0].keyboard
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
            link = f"[{lcsc}](https://www.lcsc.com/product-detail/{lcsc}.html)" if lcsc else ""
            out.append(f"| {what} | {numbers} | {maker} | {link} |")
        out.append("")
    return "\n".join(out[:-1]) + "\n"

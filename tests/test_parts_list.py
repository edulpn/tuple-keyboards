"""The parts list against the boards it is for."""
import csv
import io
import re
from pathlib import Path

import pytest

from tuple_kb.__main__ import on_either_half
from tuple_kb.build import parts_list
from tuple_kb.build.half_board import lay_out
from tuple_kb.build.parts_list import part_of
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins

KEYBOARD, PLUGINS = load_keyboards()["tuple58"], load_plugins()
DESIGNS = {build: resolve(KEYBOARD, build, PLUGINS) for build in KEYBOARD.builds}
PAGE = Path(__file__).parents[1] / "keyboards" / KEYBOARD.id / "parts.md"


def page() -> str:
    return parts_list.page(list(DESIGNS.values()), on_either_half(KEYBOARD, PLUGINS))


@pytest.mark.parametrize("build", DESIGNS)
def test_every_part_is_counted(build):
    design = DESIGNS[build]
    counted = parts_list.count(design)
    placed = [part.ref for half in design.halves.values() for part in lay_out(design).parts
              if (kind := part_of(half.parts, part.ref)) and kind.bought]
    assert sum(n for (section, *_), n in counted.items() if section == "Half boards") == len(placed)
    of = {what: n for (_, what, _, _), n in counted.items()}
    keys = 2 * len(KEYBOARD.keys)
    assert of["MX hotswap socket"] == of["MX switch"] == keys
    diodes = {section: n for (section, what, _, _), n in counted.items() if what == "1N4148W diode, SOD-123"}
    assert diodes == {"Half boards": keys, "Modules": 1}            # the knob's button has one too
    assert sum(n for what, n in of.items() if "keycap" in what) == keys
    assert not any("holes for" in what for what in of)


def test_all_but_the_jumpers_is_on_some_build():
    refs = {part.ref for part in lay_out(DESIGNS["wired"]).parts}
    bought = {ref for design in DESIGNS.values() for half in design.halves.values() for ref in refs if part_of(half.parts, ref)}
    assert {ref.split("-")[0] for ref in refs - bought} == {"jumper"}


def test_a_cart_has_only_what_a_shop_can_find():
    for design in DESIGNS.values():
        rows = list(csv.DictReader(io.StringIO(parts_list.cart(design))))
        assert rows and all(row["LCSC Part Number"] for row in rows)
        assert all(int(row["Quantity"]) > 0 for row in rows)


def test_the_page_is_up_to_date():
    assert PAGE.read_text() == page(), "write it again with: python3 -m tests.test_parts_list"


def test_the_page_has_every_module():
    assert all(f"`{plugin.id}-gerbers.zip`" in page() for plugin in PLUGINS.values() if plugin.carrier)


def test_the_page_in_the_output_folder_links_to_the_repository(tmp_path):
    parts_list.files(list(DESIGNS.values()), (), tmp_path)
    links = re.findall(r"\]\(([^)]*)\)", (tmp_path / "parts.md").read_text())
    assert links and all(link.startswith("https://") for link in links)


def test_builds_with_another_module_say_only_what_is_different():
    instead = parts_list.page(list(DESIGNS.values())).split("## `wired-trackball`")[1]
    assert "| 34 mm ball" in instead and "| +1 |" in instead and "| −1 |" in instead and "MX switch" not in instead


def test_one_number_is_one_part():
    numbers = {}
    for design in DESIGNS.values():
        for _, what, _, lcsc in parts_list.count(design):
            if lcsc:
                assert numbers.setdefault(lcsc, what) == what


if __name__ == "__main__":
    PAGE.write_text(page())

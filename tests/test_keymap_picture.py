"""The picture of the keymap, which text can be compared for, unlike the other pictures."""
import re
from itertools import combinations
from pathlib import Path

from tuple_kb.build.firmware import common
from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins
from tuple_kb.render import keymap

KEYBOARD = load_keyboards()["tuple58"]
DESIGN = resolve(KEYBOARD, next(iter(KEYBOARD.builds)), load_plugins())


def test_it_is_up_to_date():
    file = Path(__file__).parents[1] / "keyboards" / KEYBOARD.id / "images" / "keymap.svg"
    assert file.read_text() == keymap.drawn(DESIGN), "copy it from out/, after: python3 -m tuple_kb render"


def test_it_has_every_layer_with_keys_of_its_own():
    titles = re.findall(r'font-weight="bold"[^>]*>(\w+)<', keymap.drawn(DESIGN))
    assert titles == [layer.name for layer in KEYBOARD.layers if layer.name != "aim"]


def test_it_is_the_same_for_every_module():
    keyboard, name = KEYBOARD.with_modules("wired", {"lhs": "knob-ec11", "rhs": "keys-choc4"})
    assert keymap.drawn(resolve(keyboard, name, load_plugins())) == keymap.drawn(DESIGN)


def test_nothing_lies_on_something_else():
    places = common.positions(DESIGN)
    knobs = {common.first_key(DESIGN, side) - 1 for side in common.SIDES}
    reach = [(place.x, place.y, keymap.KNOB if i in knobs else 0.5) for i, place in enumerate(places) if not place.turn and place.h == 1]
    assert min(max(abs(x - u) - r - s, abs(y - w) - r - s) for (x, y, r), (u, w, s) in combinations(reach, 2)) > -1e-6

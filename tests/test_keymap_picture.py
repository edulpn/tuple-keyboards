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
    assert titles == [*(layer.name for layer in KEYBOARD.layers if layer.name != "aim"), "modules"]


def test_it_has_every_module_with_something_to_press_or_turn():
    words = re.findall(r">([^<]+)</text>", keymap.drawn(DESIGN).partition(">modules<")[2])
    assert {"Knob", "Four sliders", "Four low-profile keys", "Four toggle switches", "Module with its own controller"} <= set(words)
    assert {"↺ Vol −", "⊙ Mute", "↑ pointer faster", "F20", "aim"} <= set(words)


def test_it_is_the_same_for_every_module():
    keyboard, name = KEYBOARD.with_modules("wired", {"lhs": "knob-ec11", "rhs": "keys-choc4"})
    assert keymap.drawn(resolve(keyboard, name, load_plugins())) == keymap.drawn(DESIGN)


def test_nothing_lies_on_something_else():
    places = common.positions(DESIGN)
    upright = [(place.x, place.y) for place in places if not place.turn and place.h == 1]
    assert min(max(abs(x - u), abs(y - w)) for (x, y), (u, w) in combinations(upright, 2)) > 1 - 1e-6

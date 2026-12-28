"""The picture of the keymap, which text can be compared for, unlike the other pictures."""
import re
from pathlib import Path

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


def test_without_a_pointer_it_leaves_out_the_layers_for_one():
    keyboard, name = KEYBOARD.with_modules("wired", {"lhs": "knob-ec11", "rhs": "keys-choc4"})
    picture = keymap.drawn(resolve(keyboard, name, load_plugins()))
    assert "hold: scroll" not in picture and re.findall(r'font-weight="bold"[^>]*>(\w+)<', picture) == ["base", "fn", "system", "boot"]

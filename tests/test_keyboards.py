"""The standard checks every keyboard gets by being in its folder."""
import pytest

from tuple_kb.core.resolver import resolve
from tuple_kb.registry import load_keyboards, load_plugins

PLUGINS = load_plugins()
KEYBOARDS = load_keyboards()


@pytest.mark.parametrize("keyboard, build", [(k, b) for k in KEYBOARDS.values() for b in k.builds],
                         ids=lambda value: value if isinstance(value, str) else value.id)
def test_every_build_resolves(keyboard, build):
    design = resolve(keyboard, build, PLUGINS)
    assert (design.keyboard, design.build) == (keyboard, build)


@pytest.mark.parametrize("keyboard", KEYBOARDS.values(), ids=lambda k: k.id)
def test_every_build_has_the_same_board(keyboard):
    designs = [resolve(keyboard, build, PLUGINS) for build in keyboard.builds]
    assert all(d.board == designs[0].board for d in designs)
    fitted = {place for d in designs for half in d.halves.values() for place in half.parts}
    assert set(designs[0].board) == fitted

import sys
from dataclasses import replace

import pytest

from tuple_kb import registry

PLUGIN = """
from tuple_kb.core.plugin import Kind, Plugin
PLUGIN = Plugin("{id}", Kind.{kind}, "made for a test", frozenset({{"qmk"}}))
"""


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """An empty project; returns a function that adds a plugin to it."""
    for name in [m for m in sys.modules if m.split(".")[0] == "plugins"]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.syspath_prepend(tmp_path)

    def add(path, **plugin):
        place = tmp_path / "plugins" / path
        place.mkdir(parents=True)
        for parent in (tmp_path / "plugins", place.parent):
            (parent / "__init__.py").touch()
        (place / "__init__.py").write_text(PLUGIN.format(**plugin))
    yield add
    for name in [m for m in sys.modules if m.split(".")[0] == "plugins"]:
        del sys.modules[name]


def test_a_folder_is_all_it_takes(folder):
    folder("links/two_cans", id="two-cans", kind="LINK")
    assert list(registry.load_plugins()) == ["two-cans"]


def test_underscored_folders_are_skipped(folder):
    folder("links/two_cans", id="two-cans", kind="LINK")
    folder("links/_draft", id="draft", kind="LINK")
    assert list(registry.load_plugins()) == ["two-cans"]


@pytest.mark.parametrize("path, plugin, message", [
    ("links/two_cans", dict(id="string", kind="LINK"), "holds the link plugin 'string'"),
    ("links/two_cans", dict(id="two-cans", kind="POWER"), "holds the power plugin 'two-cans'"),
    ("toys/two_cans", dict(id="two-cans", kind="LINK"), "plugins/toys is not a kind of plugin"),
])
def test_a_misplaced_plugin_is_refused(folder, path, plugin, message):
    folder(path, **plugin)
    with pytest.raises(ValueError, match=message):
        registry.load_plugins()


def test_a_misnamed_keyboard_is_refused(monkeypatch):
    monkeypatch.setattr(registry, "_folders", lambda package: ["tuple58"])
    keyboard = registry.load_keyboards()["tuple58"]
    monkeypatch.setattr(sys.modules["keyboards.tuple58"], "KEYBOARD", replace(keyboard, id="tuple42"))
    with pytest.raises(ValueError, match="keyboards/tuple58 holds the keyboard 'tuple42'"):
        registry.load_keyboards()


def test_two_plugins_with_one_name_are_refused(folder):
    folder("links/twin", id="twin", kind="LINK")
    folder("power/twin", id="twin", kind="POWER")
    with pytest.raises(ValueError, match="two plugins are called 'twin'"):
        registry.load_plugins()

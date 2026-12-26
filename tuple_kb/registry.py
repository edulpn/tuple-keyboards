"""Finds the plugins in plugins/ and the keyboards in keyboards/. A folder there is all it takes to add one."""
import importlib
import pkgutil
from collections.abc import Mapping

from tuple_kb.core.keyboard import Keyboard
from tuple_kb.core.plugin import Kind, Plugin

FOLDERS: Mapping[Kind, str] = {
    Kind.CONTROLLER: "controllers", Kind.MATRIX: "matrices", Kind.SWITCH: "switches", Kind.LIGHTING: "lighting",
    Kind.LINK: "links", Kind.POWER: "power", Kind.MODULE: "modules",
}


def load_plugins() -> dict[str, Plugin]:
    """Every plugin by id. A folder name starting with an underscore is skipped."""
    kinds = {folder: kind for kind, folder in FOLDERS.items()}
    out = {}
    for folder in _folders("plugins"):
        if folder not in kinds:
            raise ValueError(f"plugins/{folder} is not a kind of plugin; the kinds are {', '.join(kinds)}")
        for name in _folders(f"plugins.{folder}"):
            plugin = importlib.import_module(f"plugins.{folder}.{name}").PLUGIN
            if (plugin.id, plugin.kind) != (name.replace("_", "-"), kinds[folder]):
                raise ValueError(f"plugins/{folder}/{name} holds the {plugin.kind} plugin '{plugin.id}'")
            if plugin.id in out:
                raise ValueError(f"two plugins are called '{plugin.id}'")
            out[plugin.id] = plugin
    return out


def load_keyboards() -> dict[str, Keyboard]:
    """Every keyboard by id."""
    out = {name: importlib.import_module(f"keyboards.{name}").KEYBOARD for name in _folders("keyboards")}
    for name, keyboard in out.items():
        if keyboard.id != name:
            raise ValueError(f"keyboards/{name} holds the keyboard '{keyboard.id}'")
    return out


def _folders(package: str) -> list[str]:
    path = importlib.import_module(package).__path__
    return sorted(m.name for m in pkgutil.iter_modules(path) if m.ispkg and not m.name.startswith("_"))

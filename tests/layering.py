"""The import rules of docs/code.md, as a function of a source tree."""
import ast
import sys
from collections.abc import Iterator
from pathlib import Path

# folder: (the project's packages it may import, the outside packages it may import; None = any but the tools)
LAYERS = {
    "tuple_kb/core": (("tuple_kb.core",), ("numpy", "shapely")),
    "tuple_kb/backends": (("tuple_kb.core", "tuple_kb.backends"), None),
    "tuple_kb/build": (("tuple_kb.core", "tuple_kb.backends", "tuple_kb.build"), None),
    "tuple_kb/verify": (("tuple_kb.core", "tuple_kb.backends", "tuple_kb.build", "tuple_kb.verify"), None),
    "tuple_kb/render": (("tuple_kb.core", "tuple_kb.backends", "tuple_kb.build", "tuple_kb.render"), None),
    "plugins": (("tuple_kb.core",), ("shapely",)),
    "keyboards": (("tuple_kb.core",), ()),
}
TOOLS = {"pcbnew": "tuple_kb/backends/kicad",
         "cadquery": "tuple_kb/backends/cad", "OCP": "tuple_kb/backends/cad", "vtk": "tuple_kb/backends/cad"}
TOP = ("tuple_kb/__init__.py", "tuple_kb/__main__.py", "tuple_kb/registry.py",         # these put the layers together
       "tuple_kb/cartridge.py")                                                         # and this is for the finished keyboard
PROJECT = ("tuple_kb", "plugins", "keyboards", "tests")


def violations(root: Path) -> list[str]:
    out = []
    for folder in ("tuple_kb", "plugins", "keyboards"):
        for path in sorted((root / folder).rglob("*.py")):
            name = path.relative_to(root).as_posix()
            layer = next((rule for start, rule in LAYERS.items() if name.startswith(start + "/")), None)
            if layer is None and name not in TOP:
                out.append(f"{name} is in no layer")
                continue
            out += [f"{name} imports {module}" for module in _imports(path, name) if not _allowed(name, layer, module)]
    return out


def _allowed(name: str, layer, module: str) -> bool:
    top = module.split(".")[0]
    if top in TOOLS:
        return name.startswith(TOOLS[top] + "/")
    if layer is None or top in sys.stdlib_module_names:
        return True
    project, outside = layer
    if top == "keyboards" and name.startswith("keyboards/"):
        return module.split(".")[1:2] == name.split("/")[1:2]              # a keyboard may be split over files of its own
    if top == "plugins" and name.startswith("plugins/"):
        return len(module.split(".")) > 3 and module.split(".")[1:3] == name.split("/")[1:3]       # and so may a plugin
    if top in PROJECT:
        return any(module == p or module.startswith(p + ".") for p in project)
    return outside is None or top in outside


def _imports(path: Path, name: str) -> Iterator[str]:
    package = name.split("/")[:-1]
    for node in ast.walk(ast.parse(path.read_text(), name)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[:len(package) - node.level + 1] if node.level else []
            base += node.module.split(".") if node.module else []
            yield from (".".join([*base, alias.name]) for alias in node.names)

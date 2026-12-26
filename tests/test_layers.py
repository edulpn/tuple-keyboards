from pathlib import Path

import pytest

from tests.layering import violations

ROOT = Path(__file__).parents[1]


def test_the_import_rules_hold():
    assert violations(ROOT) == []


@pytest.mark.parametrize("name, source", [
    ("tuple_kb/core/a.py", "import tuple_kb.registry"),
    ("tuple_kb/core/a.py", "from tuple_kb import registry"),
    ("tuple_kb/core/a.py", "from .. import registry"),
    ("tuple_kb/core/a.py", "import cadquery"),
    ("tuple_kb/core/a.py", "def f():\n    import scipy"),
    ("tuple_kb/backends/kicad/a.py", "from tuple_kb.build import board"),
    ("tuple_kb/build/a.py", "import pcbnew"),
    ("tuple_kb/backends/cad/a.py", "import pcbnew"),
    ("tuple_kb/verify/a.py", "from tuple_kb.render import views"),
    ("tuple_kb/__main__.py", "import pcbnew"),
    ("tuple_kb/utils/a.py", "import json"),
    ("tuple_kb/a.py", "import json"),
    ("plugins/modules/a/__init__.py", "import numpy"),
    ("plugins/modules/a/__init__.py", "import cadquery"),
    ("plugins/modules/a/__init__.py", "from plugins.modules.b.board import CARRIER"),
    ("plugins/modules/a/__init__.py", "from plugins.links.a.board import CARRIER"),
    ("plugins/modules/a/__init__.py", "from tuple_kb.build import case"),
    ("plugins/modules/a/__init__.py", "from plugins.modules import b"),
    ("keyboards/a/__init__.py", "from plugins.modules.knob_ec11 import PLUGIN"),
    ("keyboards/a/__init__.py", "from keyboards.b.wires import WIRES"),
    ("keyboards/a/__init__.py", "from keyboards import b"),
    ("tuple_kb/core/a.py", "from keyboards.a.wires import WIRES"),
])
def test_a_forbidden_import_is_found(tmp_path, name, source):
    path = tmp_path / name
    path.parent.mkdir(parents=True)
    path.write_text(source + "\n")
    assert len(violations(tmp_path)) == 1


@pytest.mark.parametrize("name, source", [
    ("tuple_kb/core/a.py", "import json\nimport shapely.geometry\nfrom tuple_kb.core import parts\nfrom . import parts"),
    ("tuple_kb/backends/kicad/a.py", "import pcbnew\nfrom tuple_kb.core.parts import Part"),
    ("keyboards/a/__init__.py", "from keyboards.a.wires import WIRES"),
    ("tuple_kb/registry.py", "from tuple_kb.core.plugin import Plugin"),
    ("plugins/modules/a/__init__.py", "from tuple_kb.core import parts"),
    ("plugins/modules/a/__init__.py", "from shapely.geometry import box\nfrom plugins.modules.a.board import CARRIER"),
])
def test_an_allowed_import_is_not(tmp_path, name, source):
    path = tmp_path / name
    path.parent.mkdir(parents=True)
    path.write_text(source + "\n")
    assert violations(tmp_path) == []

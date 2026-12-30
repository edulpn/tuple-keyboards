"""A part that could be soldered in turned round has a mark that shows how it goes."""
import pytest

from tuple_kb.core.footprints import FOOTPRINTS
from tuple_kb.registry import load_plugins

EITHER_WAY = {"0805-both-faces", "0805-above", "0805-below", "1206-both-faces", "fuse-1812-both-faces", "sod-323-both-faces",
              "slide-switch", "button-6mm", "toggle-mts-102",                     # these work both ways
              "choc-hotswap-below",                             # its posts only go into their holes one way
              "solder-jumper-both-faces"}                       # and this is no part to turn
NAMED = {"tps43-pads": "RDY", "pmw3610-below": "PIN 1", "screen-wires": "VCC", "adapter-wires": "RAW"}     # printed as text on the board


def turned(footprint) -> bool:
    """Whether its pads look the same after half a turn, though they are others."""
    place = {(round(p.at[0], 2), round(p.at[1], 2), p.faces, p.size, p.round): p.name for p in footprint.pads}
    middle = [sum(at[i] for at in place) / len(place) for i in (0, 1)]
    other = {(round(2 * middle[0] - x, 2), round(2 * middle[1] - y, 2), *rest): name for (x, y, *rest), name in place.items()}
    return place.keys() == other.keys() and place != other


@pytest.mark.parametrize("name", FOOTPRINTS)
def test_it_shows_which_way_round(name):
    f = FOOTPRINTS[name]
    assert not turned(f) or f.marks or name in EITHER_WAY or name in NAMED


@pytest.mark.parametrize("name", NAMED)
def test_the_names_are_printed(name):
    boards = [plugin.carrier for plugin in load_plugins().values() if plugin.carrier]
    ours = [board for board in boards if any(part.footprint == name for part in board.parts.values())]
    assert ours and all(NAMED[name] in {text.text for text in board.texts} for board in ours)

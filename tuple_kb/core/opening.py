"""For a module whose board hangs in the half board's opening, with its connector on top and that one's mouth to the left."""
from shapely.geometry import box

from tuple_kb.core.solids import Prism

# where the cable runs, from the bay's middle and up from the lid's top, in mm: out of the half board's connector to the right, down through
# the opening, and under the board to the left and back again
CABLE = (Prism(box(-12.9, -5.75, -10.8, 5.75), -11.0, -10.0), Prism(box(-11.2, -5.75, -10.0, 5.75), -15.2, -11.0),
         Prism(box(-31.0, -5.75, -10.3, 5.75), -19.0, -15.2))

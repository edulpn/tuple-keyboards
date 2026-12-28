"""The trackball's printed parts: a cup in the lid, three bearings, a gauge to set them by, and a ring to carry it with.

The ball lies in the cup on three bearings and comes out by hand. The cup ends in a cone, as it is printed upside down, and at the
end of that the sensor's lens lies against it, held there by the sensor's board.

Shapes that are turned are drawn as half of a cut through the middle of the ball: x is the distance from the upright through it, y
the height above it.
"""
from math import cos, radians, sin

from shapely import affinity
from shapely.geometry import Point, Polygon, box

from plugins.modules.trackball_34.board import BALL_X, CARRIER
from tuple_kb.core.plugin import Body, Print
from tuple_kb.core.solids import THINNEST, XYZ, Bar, Cylinder, Prism, Step, Turned, rectangle

BALL = 17.0                             # mm, its radius
MIDDLE = 3.0                            # how far the ball's middle is above the lid's top: 20 of its 34 mm show
AT = (BALL_X, 0.0, MIDDLE)
UPSIDE_DOWN = (0.0, 0.0, -1.0)            # how the lid is printed too
LID_TOP, LID_UNDER = -MIDDLE, -MIDDLE - 2.0

# the cup
HOLE, HOLE_DEEP, BEVEL = 18.0, 3.4, 0.5         # the hole in the lid: the ring's tabs go between it and the ball
GAP, CONE, CONE_GAP, WALL = 0.6, 50.0, 0.5, 1.2     # the ball's room; the cone's degrees from upright, and the ball's room there
SEAT = -BALL - 2.4                      # the lens: PixArt's 2.4 mm below what it looks at
CABLE_SIDE = -12.6                      # the cup is flat on this side below the half board's top, for the cable to come down

# the bearings, a third of a turn apart: square bars that stand on an edge, as the hole for one prints without support that way.
# The ball lies on the edge of a printed one's dish, or on a 2 mm ceramic ball in the other kind
LOW, THIRDS = 25.0, (0.0, 120.0, 240.0)         # degrees below the ball's middle, and round it. Higher up they hold it against a push from
                                                # the side, lower down it rolls lighter
BEARING, PLAY, DISH, BEAD = 3.8, 0.3, 1.2, 1.0         # the bar's side, the hole's more than that; radii of the dish and the ball
HOUSING = (BEARING + PLAY) / 2**0.5 + THINNEST  # the radius of the plastic round such a hole
FOOT = BALL + 2.4                       # where a bearing ends, from the ball's middle
# A bar that is 0.1 mm too long would lift the ball by 0.24 mm, more than the sensor takes. So its hole is deeper than it needs, and it
# is glued where it touches the ball while that lies on the gauge. Something thin pushes it there, through a hole behind it
BEHIND_IT, PUSH = 0.3, 1.6              # how much deeper; that hole's side, square and on an edge like the bar's own
HOUSED = Polygon([(0, 15.0), (HOUSING, 15.0), (HOUSING, FOOT + BEHIND_IT + THINNEST - 0.4), (HOUSING - 0.4, FOOT + BEHIND_IT + THINNEST),
                  (0, FOOT + BEHIND_IT + THINNEST)])            # tapered at its end, where the frame is close

# the ring: its tabs go down through three notches in the hole's edge and turn into the grooves beside them
NOTCHES, TAB, TURN = (60.0, 180.0, 300.0), 12.5, 27.0       # degrees: where, half a tab's width, and how far they turn
GROOVE, RING_TOP = HOLE + 1.0, 4.6


def _circle(radius: float) -> Polygon:
    return Point(0, 0).buffer(radius, quad_segs=32)


def _half(shape: Polygon, low: float, high: float) -> Polygon:
    """What a cut has on one side of the upright, between two heights."""
    return shape.intersection(box(0, low, 100, high))


def _mirrored(*corners: tuple[float, float]) -> Polygon:
    """Both sides of the upright, from the corners of one, downwards."""
    return Polygon([*corners, *((-x, y) for x, y in reversed(corners))])


def _round(shape: Polygon, *turns: float, wide: float = 0.0) -> tuple[Turned, ...]:
    """Turned about the upright: all round, or `wide` degrees to both sides of each of the `turns`."""
    return tuple(Turned(shape, AT, arc=(turn - wide, turn + wide)) for turn in turns) or (Turned(shape, AT),)


def _towards(turn: float) -> XYZ:
    """From the ball's middle to a bearing."""
    return cos(radians(LOW)) * cos(radians(turn)), cos(radians(LOW)) * sin(radians(turn)), -sin(radians(LOW))


def _bar(side: float, start: float, stop: float, turn: float = THIRDS[0]) -> Bar:
    """Square, towards a bearing, from one distance from the ball's middle to another."""
    return Bar(affinity.rotate(rectangle((side, side)), 45), start, stop, AT, _towards(turn))


_touches = (BALL + CONE_GAP) * cos(radians(CONE)), -(BALL + CONE_GAP) * sin(radians(CONE))
_hole_end = LID_TOP - HOLE_DEEP
_CAVITY = (_circle(BALL + GAP)
           .union(_mirrored(_touches, (0, -(BALL + CONE_GAP) / sin(radians(CONE)))))
           .union(_mirrored((HOLE, 0), (HOLE, _hole_end), (HOLE - 6.4, _hole_end - 6.4))))
_CUP = _half(_CAVITY.buffer(WALL, join_style="mitre"), SEAT, LID_UNDER + 1)
_BEVELLED = _mirrored((HOLE + BEVEL + 1, LID_TOP + 1), (HOLE, LID_TOP - BEVEL), (0, LID_TOP - BEVEL))
_HOLLOW = _half(_CAVITY.union(_BEVELLED), SEAT - 1, LID_TOP + 1)
_GROOVE = Polygon([(HOLE - 0.5, LID_TOP - 1), (HOLE, LID_TOP - 1), (GROOVE, LID_TOP - 2), (GROOVE, _hole_end + 1.2),
                   (HOLE - 0.5, _hole_end - 0.3)])
_NOTCH = box(HOLE - 0.7, _hole_end + 1.0, GROOVE + 0.1, LID_TOP + 1)    # no face in line with the groove's: CAD trips over that
_BEHIND = _half(_mirrored((GROOVE + WALL, LID_UNDER + 1), (GROOVE + WALL, _hole_end + 0.5), (HOLE - 1, _hole_end - 2.7)), -20, 0)
_middle_of_turn = tuple(turn + TURN / 2 for turn in NOTCHES)
_wide = TAB + 1.0                                               # a notch, on both sides of its middle

_POST, _INSERT = 2.4, 1.6
_BOARD = MIDDLE + SEAT - 3.4            # its top, below the lid's: PixArt's distance again
_POST_END = _BOARD + 0.1                # so that the screws press the lens against the cup
_posts = tuple(Cylinder(at, _POST, _POST_END, -6.0) for at in CARRIER.screws)

_DISH_TOP = (BALL**2 - DISH**2) ** 0.5
_SPHERE = _half(_circle(BALL), -BALL, BALL)

# In the place of the sensor's board and the lens: its peg ends where the ball's lowest point belongs
_PEG = 3.2
_x0, _y0, _x1, _y1 = CARRIER.outline
_GAUGE = Print((Step("add", (Prism(box(_x0, _y0, _x1, _y1), _BOARD - 2.0, _BOARD),
                             Cylinder((BALL_X, 0.0), 6.0, _BOARD - 1.0, MIDDLE + SEAT),
                             Cylinder((BALL_X, 0.0), _PEG, _BOARD - 1.0, MIDDLE - BALL))),
                Step("cut", tuple(Cylinder(at, 1.2, _BOARD - 3.0, _BOARD + 1.0) for at in CARRIER.screws))))


def _bearing(top: float, hole: float, deep: float) -> Print:
    """Lies in the cup's first hole here, and is printed standing on its foot."""
    away = _towards(THIRDS[0])
    return Print((Step("add", (_bar(BEARING, top, FOOT),)), Step("cut", (Turned(box(0, top - 1, hole, top + deep), AT, away),))),
                 up=tuple(-v for v in away), count=len(THIRDS))


_RING = _half(_mirrored((HOLE + 0.9, LID_TOP + 0.1), (HOLE + 0.9, 0), (HOLE + 0.2, RING_TOP)), LID_TOP, RING_TOP).difference(
    _circle(BALL + 0.35))
_TABS = Polygon([(BALL + 0.05, LID_TOP + 1), (HOLE - 0.15, LID_TOP + 1), (HOLE - 0.15, LID_TOP - 1.15), (GROOVE - 0.2, LID_TOP - 2.05),
                 (GROOVE - 0.2, LID_TOP - 2.2), (BALL + 0.05, LID_TOP - 2.2)])

_CUP_ADDED = (*_round(_CUP), *_round(_BEHIND, *_middle_of_turn, wide=_wide + TURN / 2 + 4), *_posts,
              *(Turned(HOUSED, AT, _towards(turn)) for turn in THIRDS))
_CUP_CUT = (*_round(_HOLLOW), *_round(_GROOVE, *_middle_of_turn, wide=_wide + TURN / 2 + 0.5),
            *_round(_NOTCH, *NOTCHES, wide=_wide),
            *(_bar(BEARING + PLAY, 15.0, FOOT + BEHIND_IT, turn) for turn in THIRDS),
            *(_bar(PUSH, FOOT, FOOT + 3.0, turn) for turn in THIRDS),
            Prism(box(BALL_X - 20, -6.5, BALL_X + CABLE_SIDE, 6.5), -16.0, -10.2),
            *(Cylinder(at, _INSERT, _POST_END - 1, _POST_END + 3.7) for at in CARRIER.screws))

BODY = Body(
    lid_add=_CUP_ADDED,
    lid_cut=_CUP_CUT,
    inserts=tuple(Cylinder(at, _INSERT, _POST_END, _POST_END + 3.0) for at in CARRIER.screws),
    board=_BOARD,
    fills=(Turned(_SPHERE, AT), *(_bar(BEARING, BALL, FOOT, turn) for turn in THIRDS),
           Prism(rectangle((8.6, 13.65), at=(BALL_X, 1.175)), _BOARD, MIDDLE + SEAT),                  # the lens
           *(Cylinder(at, 1.9, _BOARD - 3.2, _BOARD - 1.6) for at in CARRIER.screws)),                  # the screws' heads
    # out of the half board's connector to the right, down through the opening, and under the board to the left and back again
    cable=(Prism(box(-12.9, -5.75, -10.8, 5.75), -11.0, -10.0), Prism(box(-11.2, -5.75, -10.0, 5.75), -15.2, -11.0),
           Prism(box(-31.0, -5.75, -10.3, 5.75), -19.0, -15.2)),
    prints={
        "bearing": _bearing(_DISH_TOP, DISH, 0.4),
        "bearing-for-2mm-ball": _bearing(BALL + 0.6, BEAD + 0.05, 2 * BEAD - 0.6),
        "bearing-gauge": _GAUGE,
        "carrying-ring": Print((Step("add", (*_round(_RING), *_round(_TABS, *(turn + TURN for turn in NOTCHES), wide=TAB))),), UPSIDE_DOWN),
        # the cup by itself, to try the ball before anything else is made
        "cup-to-try": Print((Step("add", (Cylinder((BALL_X, 0.0), GROOVE + 3, -2.0, 0.0), *_CUP_ADDED)), Step("cut", _CUP_CUT)),
                            UPSIDE_DOWN),
    },
    seen=(Turned(_half(_circle(BALL), LID_TOP, BALL), AT),),
)

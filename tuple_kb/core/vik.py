"""The logo of VIK, the module connector's standard, which asks for it on every board that keeps to it.

By Sadek Baroudi, CERN-OHL-P-2.0: https://github.com/sadekbaroudi/vik, `vik-logo-small`. Its lines are drawn wider here than there,
as JLCPCB prints nothing under 0.15 mm.
"""
from tuple_kb.core.board import XY, Drawing

WIDTH = 0.15                                    # mm
_LINES = (
    ((-2.384, 1.520), (2.380, 1.520)), ((2.380, 1.520), (-0.002, -2.606)), ((-0.002, -2.606), (-2.384, 1.520)),
    ((0.741, 1.793), (2.870, 1.794)), ((2.870, 1.794), (2.375, 0.938)),
    ((1.064, -1.352), (0.000, -3.195)), ((0.000, -3.195), (-0.493, -2.339)),
    ((-1.816, -0.037), (-2.880, 1.806)), ((-2.880, 1.806), (-1.892, 1.806)),
)


def logo(at: XY, face: str, scale: float = 1.0) -> Drawing:
    """5.8 mm wide and 5.0 high at its smallest."""
    return Drawing("VIK", tuple(tuple((x * scale, y * scale) for x, y in line) for line in _LINES), at, face, WIDTH)

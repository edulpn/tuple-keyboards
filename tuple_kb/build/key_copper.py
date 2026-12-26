"""The copper of the keys, laid by hand: one pattern for every key, and a grid that joins the keys.

Face F carries what runs sideways: the rows, and each column's way to the controller. Face B carries what runs away from
you and back: the columns, the LEDs' 5 V and their data, which goes down one column after the other. So the two only meet
where a via joins them. Points in a key are from its switch's centre, and turn with it.
"""
from collections.abc import Iterator, Mapping, Sequence

from shapely import affinity
from shapely.geometry import Point

from tuple_kb.core import schematic
from tuple_kb.core.board import XY, Track, Via
from tuple_kb.core.footprints import SOCKET_HOLES
from tuple_kb.core.geometry import key_centre
from tuple_kb.core.keyboard import Key
from tuple_kb.core.resolver import Design

TRACK, SUPPLY, TRUNK = 0.25, 0.4, 0.6       # mm: signals, 5 V in a key, 5 V along the keys
CONTROLLER_END = 1.5                        # from the controller's end away from USB to the pins D9 and D10
PARTS_Y = -8.25                             # the diode and the LED's capacitor

# where the grid's lines pass a key
COLUMN_X, DATA_X, SUPPLY_X, BACK_X = -7.6, 7.8, 8.6, -8.72      # face B; BACK_X: the LEDs' data on its way back to the next column
ROW_Y, LANES_Y, BUS_Y = -9.3, (-9.95, -10.6), 8.5              # face F: a row, two columns' ways out. Face B: 5 V along the back
ARRIVE_Y = {COLUMN_X: 9.0, DATA_X: 8.5, SUPPLY_X: 9.0, BACK_X: 8.7}     # at a thumb key: far enough apart after the turn
JOG_X, JOG_STEP = 10.65, 0.6                                    # between two keys, where sideways lines change height
HOP_Y = -2.6                                                    # where the LEDs' data passes 5 V on face F, on its way to the next column
OUT = ((0.2, -7.25), (0.4, -7.05), (7.3, -7.05), (DATA_X, -7.55))     # the LEDs' data as it leaves a key, and as it arrives
IN = ((DATA_X, -3.8), (7.3, -4.3), (2.775, -4.3))
STITCHES = ((5.6, -5.8), (9.4, 0.0), (9.4, -5.6))               # ground, from face to face


class KeyCopper:
    def __init__(self, design: Design):
        self.keyboard, self.pitch = design.keyboard, design.pitch
        self.keys = {(k.row, k.col): k for k in self.keyboard.keys}
        self.thumbs = max(row for row, _ in self.keys)              # their row in the matrix, the last one
        self.tracks: list[Track] = []
        self.vias: list[Via] = []

    def at(self, key: Key, point: XY) -> XY:
        x, y = key_centre(key, self.pitch)
        turned = affinity.rotate(Point(point), key.rot, origin=(0, 0))
        return round(x + turned.x, 4), round(y + turned.y, 4)

    def track(self, net: str, face: str, points: Sequence[XY], width: float = TRACK, key: Key | None = None) -> None:
        placed = [self.at(key, p) if key else p for p in points]
        line = tuple(p for p, before in zip(placed, [None, *placed], strict=False) if p != before)
        self.tracks.append(Track(str(net), face, width, line))

    def via(self, net: str, point: XY, key: Key | None = None) -> None:
        self.vias.append(Via(str(net), self.at(key, point) if key else point))

    # ------------------------------------------------------------ inside a key
    def cell(self, key: Key, led: int) -> None:
        switch, column = schematic.switch_net(key.row, key.col), schematic.col_net(key.col)
        data_in, data_out = (schematic.led_net(led + n, len(self.keyboard.keys)) for n in (0, 1))
        y = PARTS_Y
        # the switch to its diode; past the slots to the pad that the other half uses
        self.track(switch, "F", ((-6.35, 5.08), (-6.6, 4.8), (-6.6, -2.5), (-4.3, -4.8), (-4.3, y + 1.4), (-2.9, y)), key=key)
        self.track(switch, "B", ((6.35, 5.08), (6.35, 7.0), (5.9, 7.45), (-6.2, 7.45), (-6.35, 7.3)), key=key)
        self.track(switch, "F", ((-6.35, 7.3), (-6.35, 5.08)), key=key)
        self.via(switch, (-6.35, 7.3), key)
        # the column, between the switch's middle hole and the LED
        self.track(column, "B", ((-7.085, 2.54), (-7.085, -0.965), (-5.7, -2.35), (6.135, -2.35), (7.085, -1.4)), key=key)
        self.track(column, "F", ((7.085, -1.4), (7.085, 2.54)), key=key)
        self.via(column, (7.085, -1.4), key)
        self.track(schematic.row_net(key.row), "F", ((-5.85, y), (-5.85, ROW_Y)), key=key)
        # the LED: data in above its cutout, data out below it
        self.track(data_in, "F", ((-2.775, -4.3), (-2.775, -3.5), (-2.325, -3.05), (3.85, -3.05), (4.2, -3.4), (4.2, -3.6)), key=key)
        self.track(data_in, "B", ((4.2, -3.6), (3.5, -4.3), (2.775, -4.3)), key=key)
        self.via(data_in, (4.2, -3.6), key)
        self.track(data_out, "F", ((2.775, -5.8), (2.775, -6.6), (2.325, -7.05), (0.4, -7.05), (0.2, -7.25)), key=key)
        self.track(data_out, "B", ((-2.775, -5.8), (-2.775, -6.6), (-2.325, -7.05), (0.0, -7.05), (0.2, -7.25)), key=key)
        self.via(data_out, (0.2, -7.25), key)
        # 5 V: from the trunk to the capacitor and the LED on face F, and over the cutout to the LED on face B
        five = schematic.V5
        self.track(five, "F", ((2.775, -4.3), (3.8, -4.3), (4.1, -4.6), (4.1, y + 1.65), (2.6, y)), SUPPLY, key)
        if (key.row, key.col) not in self.keyboard.apart:
            self.track(five, "F", ((4.1, y + 1.65), (4.4, y + 1.35), (SUPPLY_X, y + 1.35)), SUPPLY, key)
            self.via(five, (SUPPLY_X, y + 1.35), key)
        self.track(five, "F", ((3.8, -4.3), (5.3, -4.3), (5.6, -4.0), (5.6, -3.0)), SUPPLY, key)
        self.via(five, (5.6, -3.0), key)
        self.track(five, "B", ((-2.775, -4.3), (-2.775, -3.4), (-2.325, -2.95), (5.55, -2.95), (5.6, -3.0)), key=key)
        self.track(schematic.GND, "B", ((2.775, -5.8), (5.6, -5.8)), key=key)
        for point in STITCHES[:1] if key.row == self.thumbs else STITCHES:       # a thumb key has no neighbour's copper to pass
            self.via(schematic.GND, point, key)

    # ------------------------------------------------------------ from key to key
    def column(self, col: int) -> list[Key]:
        return [self.keys[position] for position in sorted(self.keys) if position[1] == col and position not in self.keyboard.apart]

    def down(self, net: str, face: str, x: float, start: tuple[Key, float], end: tuple[Key, float], width: float = TRACK) -> None:
        """Along a column at `x` from one key's height to another's, straight past the keys between."""
        self.track(net, face, (self.at(start[0], (x, start[1])), self.at(end[0], (x, end[1]))), width)

    def sideways(self, row: int, first: int, y: float, lane: int) -> list[XY]:
        """Along a row from column `first` to the last one, `y` below the switches. Lines that change height together turn
        one after the other, so that they stay apart."""
        points = []
        cols = [col for r, col in sorted(self.keys) if r == row and col >= first]
        for col, following in zip(cols, cols[1:], strict=False):
            here, there = (self.at(self.keys[row, c], (JOG_X if c == col else 0.0, y)) for c in (col, following))
            up = there[1] > here[1]
            x = here[0] + (lane - 1) * (JOG_STEP if up else -JOG_STEP)
            if here[1] != there[1]:
                points += [(round(x, 4), here[1]), (round(x, 4), there[1])]
        points.append(self.at(self.keys[row, cols[-1]], (JOG_X - JOG_STEP, y)))
        return points


def tracks_and_vias(design: Design) -> tuple[tuple[Track, ...], tuple[Via, ...]]:
    copper = KeyCopper(design)
    for number, index in enumerate(copper.keyboard.led_order):
        copper.cell(copper.keyboard.keys[index], number)
    for net, end in _grid(copper):
        _exit(copper, net, end)
    return tuple(copper.tracks), tuple(copper.vias)


def _exit(c: KeyCopper, net: str, end: XY) -> None:
    """From the last column to the controller: on along face F, then up or down to the pin on face B."""
    way = c.keyboard.exits.get(net)
    if not way:
        return
    points = [end]
    if way.rise is not None:
        x = way.rise_x
        points += [(x, end[1]), (x, way.rise)]
    corner = (way.x, points[-1][1])
    c.track(net, "F", [*points, corner])
    c.via(net, corner)
    pin = _pin(c, way.pin)
    c.track(net, "B", [corner, (way.x, pin[1]), pin] if way.x != pin[0] else [corner, pin])


def _pin(c: KeyCopper, name: str) -> XY:
    box = c.keyboard.controller
    x, y = SOCKET_HOLES[name][0]
    return round((box.x0 + box.x1) / 2 + x, 4), round(box.y0 + CONTROLLER_END + y, 4)


def _grid(c: KeyCopper) -> Iterator[tuple[str, XY]]:
    rows = range(c.thumbs)                              # the thumb row is joined key by key
    cols = sorted({col for _, col in c.keys})
    for row in rows:
        points = [c.at(c.keys[row, cols[0]], (-5.85, ROW_Y)), *c.sideways(row, cols[0], ROW_Y, 0)]
        c.track(schematic.row_net(row), "F", points)
        yield schematic.row_net(row), points[-1]
    chain = {c.keyboard.keys[index]: number for number, index in enumerate(c.keyboard.led_order)}
    for col in cols:
        keys = [k for k in c.column(col) if k.row in rows]
        net = schematic.col_net(col)
        c.down(net, "B", COLUMN_X, (keys[0], 2.54), (keys[-1], 2.54))
        c.down(schematic.V5, "B", SUPPLY_X, (keys[0], BUS_Y), (keys[-1], PARTS_Y + 1.35), TRUNK)
        if c.column(col)[-1] is not keys[-1]:
            _to_the_thumb(c, keys[-1], c.column(col)[-1], chain)
        for above, below in zip(keys, keys[1:], strict=False):
            data = schematic.led_net(chain[below], len(c.keys))
            c.track(data, "B", [*(c.at(above, p) for p in OUT), *(c.at(below, p) for p in IN)])
        row, lane = divmod(col, 2) if col < cols[-1] else (rows[-1], 0)     # two columns leave below each row, the last one alone
        points = [c.at(c.keys[row, col], (COLUMN_X, LANES_Y[lane])), *c.sideways(row, col, LANES_Y[lane], lane + 1)]
        c.via(net, points[0])
        c.track(net, "F", points)
        yield net, points[-1]
        if col:
            _back_up(c, c.column(col)[-1], keys[-1], keys[0], c.keys[0, col - 1], chain)
    c.track(schematic.V5, "B", _bus(c, cols), TRUNK)
    _thumb_row(c)
    # the first column's last LED leaves along the back of its key and below the row before it
    last, turn = c.keys[rows[-1], cols[0]], c.at(c.keys[rows[-2], cols[0]], (BACK_X, LANES_Y[1]))
    data = schematic.led_net(chain[last] + 1, len(c.keys))
    c.track(data, "B", [*(c.at(last, p) for p in ((-2.325, -7.05), (BACK_X + 0.5, -7.05), (BACK_X, -6.55))), turn])
    c.via(data, turn)
    points = [turn, *c.sideways(rows[-2], cols[0], LANES_Y[1], 2)]
    c.track(data, "F", points)
    yield data, points[-1]


def _to_the_thumb(c: KeyCopper, above: Key, thumb: Key, chain: Mapping[Key, int]) -> None:
    """The column, 5 V and the LEDs' data, from the last finger key to its thumb key. They leave straight and arrive straight."""
    def path(x: float, *end: XY) -> list[XY]:
        return [*_slant(c, above, thumb, x), *(c.at(thumb, p) for p in end)]
    c.track(schematic.col_net(thumb.col), "B", [c.at(above, (COLUMN_X, 2.54)), *path(COLUMN_X, (COLUMN_X, 2.54))])
    c.track(schematic.V5, "B", [c.at(above, (SUPPLY_X, PARTS_Y + 1.35)), *path(SUPPLY_X, (SUPPLY_X, PARTS_Y + 1.35))], TRUNK)
    c.track(schematic.led_net(chain[thumb], len(c.keys)), "B", [*(c.at(above, p) for p in OUT), *path(DATA_X, *IN)])


def _slant(c: KeyCopper, above: Key, thumb: Key, x: float) -> list[XY]:
    """From a finger key to a thumb key that is turned and further in: straight down, then at 45 degrees."""
    start, end = c.at(above, (x, -9.5)), c.at(thumb, (x, ARRIVE_Y[x]))
    return [start, (start[0], round(end[1] + abs(end[0] - start[0]), 4)), end]


def _back_up(c: KeyCopper, last: Key, last_finger: Key, first: Key, following: Key, chain: Mapping[Key, int]) -> None:
    """The LEDs' data from the last key of a column to the first one of the next."""
    data = schematic.led_net(chain[following], len(c.keys))
    points = [c.at(last, p) for p in ((-2.325, -7.05), (BACK_X + 0.5, -7.05), (BACK_X, -6.55))]
    if last is not last_finger:
        points += reversed(_slant(c, last_finger, last, BACK_X))
    over, across = c.at(first, (BACK_X, 0.0))[0], c.at(following, (DATA_X, HOP_Y))
    c.track(data, "B", [*points, (over, across[1])])
    c.track(data, "F", [(over, across[1]), across])
    c.via(data, (over, across[1]))
    c.via(data, across)
    c.track(data, "B", [across, *(c.at(following, p) for p in IN)])


def _thumb_row(c: KeyCopper) -> None:
    net = schematic.row_net(c.thumbs)
    thumbs = [key for position, key in sorted(c.keys.items()) if key.row == c.thumbs and position not in c.keyboard.apart]
    points = [c.at(thumbs[0], (-5.85, PARTS_Y))]
    for thumb in thumbs:
        here = c.at(thumb, (-5.85, ROW_Y))
        if thumb is not thumbs[0]:                      # over the notch between two turned keys
            points.append((round((points[-1][0] + here[0]) / 2, 4), round((points[-1][1] + here[1]) / 2 + 0.4, 4)))
        points += [here, c.at(thumb, (7.6, ROW_Y))]
    c.track(net, "F", points)


def _bus(c: KeyCopper, cols: Sequence[int]) -> list[XY]:
    """5 V along the back, over the first row."""
    points = [c.at(c.keys[0, cols[0]], (SUPPLY_X, BUS_Y))]
    for col, following in zip(cols, cols[1:], strict=False):
        here, there = (c.at(c.keys[0, n], (0.0, BUS_Y)) for n in (col, following))
        if here[1] != there[1]:             # over the lower key's corner and clear of the next column's pad
            x = round(here[0] + (10.05 if there[1] > here[1] else 9.0), 4)
            points += [(x, here[1]), (x, there[1])]
    return [*points, c.at(c.keys[0, cols[-1]], (SUPPLY_X, BUS_Y))]

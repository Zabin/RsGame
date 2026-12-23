"""
worldref.py - the world and music generators in plain Python.

The game does the same steps in Game Boy code (src/world.asm, src/sound.asm).
The tests run both and check they agree, and build.py uses the tables here.

A screen ("region") is a 10x8 grid of 16x16 blocks:
    0 ground, 1 decoration (walkable), 2 and 3 obstacles.
The outer ring, rows 3-4 and columns 4-5 are always walkable, and obstacles
only go in the four 3x2 pockets between them. Every pocket cell touches a
clear row, so nothing is ever walled in and every exit is open.

In Adventure the world itself is a maze (as on the old main branch): the
screens come in blocks of 8x8, each block a seeded maze (a recursive
backtracker, then some closed walls opened again for loops), and blocks join
through one or two gaps on each side. A closed side of a screen is a wall of
the biome's obstacle along that edge, and the pocket row or column beside it
is cleared, so every pocket cell still touches open ground: nothing is walled
in. Burrows go on dead ends (screens with one way out). Cuddle stays open.
"""

import functools

import balance

COLS, ROWS = 10, 8
NUM_BIOMES = 9           # meadow beach forest mountain lake village cave desert castle
BIOME_BLOCK = 2          # biomes come in patches of 4x4 screens (x >> 2, y >> 2)

SALT_TERRAIN, SALT_BIOME, SALT_MUSIC, SALT_CRITTER = 0x00, 0x5B, 0xA7, 0x3C
SALT_BALLOON = 0xD1
SALT_WORLD = 0x1D        # the world maze inside an 8x8 block of screens
SALT_GAP = 0xB4          # the gaps between one block and the next
SALT_BURROW = 0x8B
SALT_PEEK = 0x47
PEEK_ODDS = 6            # Cuddle: 1 screen in this many has a critter playing peekaboo
SALT_DEEP = 0x29                 # the room under a burrow
SALT_DEEP_CRITTER = SALT_CRITTER ^ 0x80
MAX_CRITTERS = 3                 # one or two on a screen, three in a room below
DEEP_CRITTERS = 3
SALT_GIANT = 0x65
GIANT_CELL = 34          # its sprite's middle is the room's: x 72, y 56

# Per biome: how likely a pocket cell is an obstacle, and how likely any
# walkable cell gets a decoration (out of 256).
OBSTACLE_CHANCE = [0x70, 0x60, 0x98, 0x88, 0x78, 0x80, 0x90, 0x60, 0x88]
DECOR_CHANCE = [0x18, 0x14, 0x14, 0x14, 0x18, 0x14, 0x18, 0x10, 0x14]
# Adventure: the world maze. Blocks of 8x8 screens (x >> 3, y >> 3); inside a
# block, each wall the maze left closed is opened again with this chance (out
# of 256), for loops.
WORLD_BLOCK = 3
WORLD_LOOPS = 48
WALL_KIND = 3            # a closed side is a wall of this obstacle
E_OPEN, S_OPEN, W_OPEN, N_OPEN = 1, 2, 4, 8
# Adventure: every dead end of the world maze but home (about 1 screen in 14)
# has a burrow down to a room. The room: a wall all round, six pillars each
# with an arm to the right or below, the way up in one inside corner and the
# treasure in the opposite one.
DEEP_DECOR = 20          # out of 256: a decoration on the room's floor
DEEP_PILLARS = [22, 24, 26, 42, 44, 46]
DEEP_CORNERS = [11, 18, 61, 68]
DEEP_TIERS = 2           # the room's critters are this many tiers tougher
TREASURE_CARROTS = 5
TREASURE_GIFTS = 1       # the treasure's stars: this many star gifts (3 until Dec 22: too quick)
# The treasure album's captions, in biome order 6 tiles each, centred.
ALBUM_NAMES = ['MEADOW', ' BEACH', 'FOREST', ' PEAKS', ' LAKE ', ' TOWN ', ' CAVE ', 'DESERT', 'CASTLE']

# Music per biome: root (semitones above C), scale, frames per step.
MAJOR_PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]
MINOR_PENTA = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22]
SUS_PENTA = [0, 2, 5, 7, 10, 12, 14, 17, 19, 22]
MUSIC = [  # (root, scale, step frames)
    (0, MAJOR_PENTA, 9),    # meadow: C major, bouncy
    (7, MAJOR_PENTA, 11),   # beach: G major, lazy
    (9, MINOR_PENTA, 10),   # forest: A minor, a little mysterious
    (2, MAJOR_PENTA, 12),   # mountain: D major, slow and wide
    (5, MAJOR_PENTA, 10),   # lake: F major, gentle
    (12, MAJOR_PENTA, 8),   # village: high C major, busy
    (4, MINOR_PENTA, 13),   # cave: E minor, slow and echoey
    (2, SUS_PENTA, 11),     # desert: D suspended, wandering
    (2, MINOR_PENTA, 9),    # castle: D minor, a little march
]
assert all(12 + root + max(scale) < 49 for root, scale, _ in MUSIC)
MELODY_LEN = 32
REST = 0xFF


def pocket(r, c):
    return r in (1, 2, 5, 6) and c in (1, 2, 3, 6, 7, 8)


class Rng:
    """16-bit xorshift (7, 9, 8) followed by hi += lo. Never reaches zero."""

    def __init__(self, hi, lo):
        self.hi, self.lo = hi & 0xFF, lo & 0xFF

    def fix(self):
        if self.hi == 0 and self.lo == 0:
            self.lo = 0x5A

    def next(self):
        hi, lo = self.hi, self.lo
        hi ^= ((hi & 1) << 7) | (lo >> 1)      # x ^= x << 7 (high byte)
        lo ^= (lo & 1) << 7                    #             (low byte)
        lo ^= hi >> 1                          # x ^= x >> 9
        hi ^= lo                               # x ^= x << 8
        hi = (hi + lo) & 0xFF                  # break the linearity
        self.hi, self.lo = hi, lo
        return hi


def rng_for(seed, x, y, salt):
    """The generator for one place in the world."""
    r = Rng((seed >> 8) ^ salt, seed & 0xFF)
    r.lo ^= x & 0xFF
    r.fix()
    r.next()
    r.hi ^= y & 0xFF
    r.fix()
    r.next()
    r.next()
    return r


def biome_at(seed, x, y):
    r = rng_for(seed, (x & 0xFF) >> BIOME_BLOCK, (y & 0xFF) >> BIOME_BLOCK, SALT_BIOME)
    return r.next() % NUM_BIOMES


def borders(seed, x, y):
    """Edges that lead into another biome: ((side, biome) or None for left/right,
    the same for up/down). Side 0 is left/top, 1 right/bottom."""
    here = biome_at(seed, x, y)
    out = []
    for steps in (((0, -1, 0), (1, 1, 0)), ((0, 0, -1), (1, 0, 1))):
        found = None
        for side, dx, dy in steps:
            b = biome_at(seed, x + dx, y + dy)
            if b != here:
                found = (side, b)
                break
        out.append(found)
    return tuple(out)


# The family garden, on the home screen of every world: 8 spots a player, all on
# blocks that are open in every world (rows 3-4, columns 4-5), from the middle
# out. A spot goes sprout, flower, bloom, 10 carrots a step, one spot at a time.
GARDEN_SPOTS = [34, 33, 36, 32, 37, 31, 38, 35,      # player 1: row 3
                45, 46, 43, 47, 42, 48, 41, 44,      # player 2: row 4
                24, 55, 25, 54, 14, 65, 15, 64]      # player 3: the columns above and below
GARDEN_SPROUT = 23       # the block kinds they are drawn as


def garden(picked):
    """{block: kind drawn} for the carrots the three players ever picked."""
    out = {}
    for p in range(3):
        n = min(24, picked[p] // 10)
        for k in range(8):
            stage = min(3, max(0, n - 3 * k))
            if stage:
                out[GARDEN_SPOTS[8 * p + k]] = GARDEN_SPROUT + (2 * p + stage - 1 if stage > 1 else 0)
    return out


def draw_cells(seed, x, y, cells, picked=(0, 0, 0)):
    """The cells as drawn: at home the garden in place of the decorations, then
    kind 5 along a top/bottom border, then kind 4 along a left/right one (the
    next biome's ground)."""
    cells = list(cells)
    if (x & 255, y & 255) == (0, 0):
        cells = [0 if c == 1 else c for c in cells]
        for i, kind in garden(picked).items():
            cells[i] = kind
    lr, ud = borders(seed, x, y)
    if ud:
        row = 7 if ud[0] else 0
        for c in range(COLS):
            if cells[row * COLS + c] < 2:       # a wall of the world maze stays
                cells[row * COLS + c] = 5
    if lr:
        col = 9 if lr[0] else 0
        for r in range(ROWS):
            if cells[r * COLS + col] < 2:
                cells[r * COLS + col] = 4
    return cells


def interior(i):
    r, c = divmod(i, COLS)
    return 1 <= r <= ROWS - 2 and 1 <= c <= COLS - 2


@functools.lru_cache(maxsize=4096)
def block_maze(seed, bx, by):
    """The 64 screens of block (bx, by): bit 0 open to the east, bit 1 open to
    the south (inside the block). A recursive backtracker from a random
    screen, then loops."""
    r = rng_for(seed, bx, by, SALT_WORLD)
    cells, seen, back = [0] * 64, [False] * 64, [0] * 64
    steps = ((1, 0), (0, 1), (-1, 0), (0, -1))       # east, south, west, north
    cur = start = r.next() & 63
    seen[cur] = True
    while True:
        cx, cy = cur & 7, cur >> 3
        ways = [d for d, (dx, dy) in enumerate(steps)
                if 0 <= cx + dx < 8 and 0 <= cy + dy < 8 and not seen[(cy + dy) * 8 + cx + dx]]
        if ways:
            d = ways[r.next() % len(ways)]
            dx, dy = steps[d]
            nxt = (cy + dy) * 8 + cx + dx
            if d < 2:
                cells[cur] |= 1 << d
            else:
                cells[nxt] |= 1 << (d - 2)
            seen[nxt] = True
            back[nxt] = d ^ 2
            cur = nxt
        elif cur == start:
            break
        else:
            dx, dy = steps[back[cur]]
            cur = (cy + dy) * 8 + cx + dx
    for i in range(64):
        for bit, inside in ((1, (i & 7) < 7), (2, (i >> 3) < 7)):
            if inside and not cells[i] & bit and r.next() < WORLD_LOOPS:
                cells[i] |= bit
    return tuple(cells)


def block_gaps(seed, bx, by):
    """The rows open on block (bx, by)'s east side and the columns open on its
    south side, as bit masks: one or two of each."""
    r = rng_for(seed, bx & 31, by & 31, SALT_GAP)
    east = (1 << (r.next() & 7)) | (1 << (r.next() & 7))
    south = (1 << (r.next() & 7)) | (1 << (r.next() & 7))
    return east, south


def open_sides(seed, x, y, adventure=True):
    """The sides of screen (x, y) that lead on: E_OPEN | S_OPEN | W_OPEN | N_OPEN.
    Cuddle has no walls."""
    if not adventure:
        return 15
    x, y = x & 255, y & 255
    bx, by, cx, cy = x >> 3, y >> 3, x & 7, y & 7
    m = block_maze(seed, bx, by)
    i = cy * 8 + cx
    out = 0
    if (m[i] & 1) if cx < 7 else (block_gaps(seed, bx, by)[0] >> cy & 1):
        out |= E_OPEN
    if (m[i] & 2) if cy < 7 else (block_gaps(seed, bx, by)[1] >> cx & 1):
        out |= S_OPEN
    if (m[i - 1] & 1) if cx > 0 else (block_gaps(seed, bx - 1, by)[0] >> cy & 1):
        out |= W_OPEN
    if (m[i - 8] & 2) if cy > 0 else (block_gaps(seed, bx, by - 1)[1] >> cx & 1):
        out |= N_OPEN
    return out


def dead_end(seed, x, y):
    return bin(open_sides(seed, x, y)).count('1') == 1


def wall_in(cells, sides):
    """A closed side: a wall along that edge, and the pocket cells next to it
    cleared, so every pocket cell still touches open ground."""
    for bit, edge, inner in ((N_OPEN, lambda i: i < COLS, lambda i: i // COLS == 1),
                             (S_OPEN, lambda i: i // COLS == ROWS - 1, lambda i: i // COLS == ROWS - 2),
                             (W_OPEN, lambda i: i % COLS == 0, lambda i: i % COLS == 1),
                             (E_OPEN, lambda i: i % COLS == COLS - 1, lambda i: i % COLS == COLS - 2)):
        if sides & bit:
            continue
        for i in range(COLS * ROWS):
            if edge(i):
                cells[i] = WALL_KIND
            elif inner(i) and pocket(*divmod(i, COLS)) and cells[i] >= 2:
                cells[i] = 0


def burrow(seed, x, y):
    """Adventure: the block of this screen's burrow down to a room, or None.
    Every dead end of the world maze has one, but home."""
    if (x & 255, y & 255) == (0, 0) or not dead_end(seed, x, y):
        return None
    biome, cells, spot = region(seed, x, y, adventure=True)
    r = rng_for(seed, x, y, SALT_BURROW)
    cell = r.next() % (COLS * ROWS)
    while not (cells[cell] < 2 and interior(cell) and cell != spot):
        cell = (cell + 1) % (COLS * ROWS)
    return cell


def far_out(x, y):
    """Screens from home, the larger way, around the wrap."""
    return max(min(v & 255, 256 - (v & 255)) for v in (x, y))


def giant(seed, x, y):
    """Does the room under screen (x, y) hold a sleepy giant?"""
    return far_out(x, y) >= balance.GIANT_FAR and \
        rng_for(seed, x, y, SALT_GIANT).next() % balance.GIANT_ODDS == 0


def room(seed, x, y):
    """The room under screen (x, y)'s burrow: (cells[80], way up, treasure)."""
    r = rng_for(seed, x, y, SALT_DEEP)
    cells = []
    for i in range(COLS * ROWS):
        if interior(i):
            cells.append(1 if r.next() >= 256 - DEEP_DECOR else 0)
        else:
            cells.append(3)
    big = giant(seed, x, y)     # a giant needs the space: no pillars
    for p in DEEP_PILLARS:
        arm = p + (1 if r.next() & 1 else COLS)
        if not big:
            cells[p] = cells[arm] = 2
    k = r.next() & 3
    up, treasure = DEEP_CORNERS[k], DEEP_CORNERS[3 - k]
    cells[up] = cells[treasure] = 0
    return cells, up, treasure


def deep_critters(seed, x, y, cells, up):
    """The blocks the room's three critters start on, away from the way up;
    or the giant's, in the middle."""
    if giant(seed, x, y):
        return [GIANT_CELL]
    r = rng_for(seed, x, y, SALT_DEEP_CRITTER)
    r.next()
    ur, uc = divmod(up, COLS)
    out = []
    for _ in range(DEEP_CRITTERS):
        cell = r.next() % (COLS * ROWS)
        while not (critter_ok(cells, cell, out)
                   and (abs(cell // COLS - ur) >= 3 or abs(cell % COLS - uc) >= 3)):
            cell = (cell + 1) % (COLS * ROWS)
        out.append(cell)
    return out


def region(seed, x, y, adventure=False):
    """Returns (biome, cells[80], carrot cell index). Adventure walls off the
    sides the world maze closes."""
    biome = biome_at(seed, x, y)
    r = rng_for(seed, x, y, SALT_TERRAIN)
    cells = []
    for i in range(COLS * ROWS):
        v = r.next()
        rr, cc = divmod(i, COLS)
        if pocket(rr, cc) and v < OBSTACLE_CHANCE[biome]:
            cells.append(2 + (v & 1))
        elif v >= 256 - DECOR_CHANCE[biome]:
            cells.append(1)
        else:
            cells.append(0)
    if adventure:
        wall_in(cells, open_sides(seed, x, y))
    spot = r.next() % (COLS * ROWS)
    while cells[spot] >= 2:
        spot = (spot + 1) % (COLS * ROWS)
    return biome, cells, spot


def critter_ok(cells, cell, taken):
    """Critters start on a walkable block away from the screen's edges."""
    r, c = divmod(cell, COLS)
    return cells[cell] < 2 and 1 <= r <= ROWS - 2 and 1 <= c <= COLS - 2 and cell not in taken


def critters(seed, x, y, cells):
    """The blocks the screen's critters start on: one or two of them."""
    r = rng_for(seed, x, y, SALT_CRITTER)
    out = []
    for _ in range(1 + (r.next() & 1)):
        cell = r.next() % (COLS * ROWS)
        while not critter_ok(cells, cell, out):
            cell = (cell + 1) % (COLS * ROWS)
        out.append(cell)
    return out


def peek(seed, x, y, cells):
    """Cuddle: the obstacle a critter hides behind on this screen, with open
    ground above it for its ears, or None. Never at home."""
    if (x & 255, y & 255) == (0, 0):
        return None
    r = rng_for(seed, x, y, SALT_PEEK)
    if r.next() % PEEK_ODDS:
        return None
    cell = r.next() % (COLS * ROWS)
    for _ in range(COLS * ROWS):
        if cell >= COLS and cells[cell] >= 2 and cells[cell - COLS] < 2:
            return cell
        cell = (cell + 1) % (COLS * ROWS)
    return None


def balloon(seed, x, y):
    """Adventure: the weapon balloon on this screen (while its carrot is still
    there), as (weapon 1-3, x pixel), or None."""
    import balance
    r = rng_for(seed, x, y, SALT_BALLOON)
    if r.next() % balance.BALLOON_ODDS:
        return None
    weapon = 1 + r.next() % 3
    return weapon, 16 + (r.next() & 127)


# Day and night: the light changes as wClock counts frames of play, in steps of
# 256 (about 4 seconds): day, dusk, night, dawn. 0 is day, 1 dusk or dawn, 2 night.
DUSK_AT, NIGHT_AT, DAWN_AT, DAY_LEN = 56, 59, 87, 90


def light(clock):
    t = (clock >> 8) % DAY_LEN
    return 0 if t < DUSK_AT else 1 if t < NIGHT_AT else 2 if t < DAWN_AT else 1


def dim(c):
    """A colour at three quarters."""
    return ((c >> 1) & 0x3DEF) + ((c >> 2) & 0x1CE7)


def shade(c, level):
    """A background colour in this light: warm at dusk, blue at night."""
    if level == 1:
        return (dim(c) & 0x7FE0) | (c & 0x1F)
    if level == 2:
        return ((c >> 1) & 0x01EF) | (dim(c) & 0x7C00)
    return c


def melody(seed, biome):
    """32 steps: a semitone number (0 = C3) or REST. Pentatonic, so never a wrong note."""
    root, scale, _ = MUSIC[biome]
    r = rng_for(seed, biome, 0, SALT_MUSIC)
    deg = 5
    out = []
    for i in range(MELODY_LEN):
        v = r.next()
        if i % 4 != 0 and v & 7 == 0:
            out.append(REST)
            continue
        step = (v >> 3) & 3                # -2, -1, +1 or +2 degrees
        deg += step - 2 if step < 2 else step - 1
        if deg < 0:                        # bounce off the ends of the range
            deg = -deg
        elif deg > 9:
            deg = 18 - deg
        if i == MELODY_LEN - 1:
            deg = 5
        out.append(12 + root + scale[deg])
    return out


def bass_note(biome, step):
    """The wave channel plays the root, then the fifth, every 4 steps."""
    root = MUSIC[biome][0]
    return 12 + root + (7 if step & 16 else 0)


def note_freq(semitone):
    """Game Boy pulse register value for a semitone above C3."""
    hz = 130.8128 * 2 ** (semitone / 12)
    return round(2048 - 131072 / hz)


def text_map(world_w=8, world_h=8, seed=0x1234):
    """A rough ASCII map of the biomes near the start, for eyeballing."""
    return '\n'.join(''.join('MBF'[biome_at(seed, x, y)] for x in range(world_w))
                     for y in range(world_h))


if __name__ == '__main__':
    import sys
    seed = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x1234
    print(text_map(32, 16, seed))
    b, cells, spot = region(seed, 0, 0)
    crit = critters(seed, 0, 0, cells)
    for rr in range(ROWS):
        print(''.join('C' if rr * COLS + cc == spot else 'k' if rr * COLS + cc in crit
                      else '.,TO'[cells[rr * COLS + cc]] for cc in range(COLS)))

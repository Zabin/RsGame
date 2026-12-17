"""
worldref.py - the world and music generators in plain Python.

The game does the same steps in Game Boy code (src/world.asm, src/sound.asm).
The tests run both and check they agree, and build.py uses the tables here.

A screen ("region") is a 10x8 grid of 16x16 blocks:
    0 ground, 1 decoration (walkable), 2 and 3 obstacles.
The outer ring, rows 3-4 and columns 4-5 are always walkable, and obstacles
only go in the four 3x2 pockets between them. Every pocket cell touches a
clear row, so nothing is ever walled in and every exit is open.
"""

COLS, ROWS = 10, 8
NUM_BIOMES = 9           # meadow beach forest mountain lake village cave desert castle
BIOME_BLOCK = 2          # biomes come in patches of 4x4 screens (x >> 2, y >> 2)

SALT_TERRAIN, SALT_BIOME, SALT_MUSIC, SALT_CRITTER = 0x00, 0x5B, 0xA7, 0x3C
SALT_BALLOON = 0xD1
MAX_CRITTERS = 2

# Per biome: how likely a pocket cell is an obstacle, and how likely any
# walkable cell gets a decoration (out of 256).
OBSTACLE_CHANCE = [0x70, 0x60, 0x98, 0x88, 0x78, 0x80, 0x90, 0x60, 0x88]
DECOR_CHANCE = [0x18, 0x14, 0x14, 0x14, 0x18, 0x14, 0x18, 0x10, 0x14]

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


def draw_cells(seed, x, y, cells):
    """The cells as drawn: kind 5 along a top/bottom border, then kind 4 along
    a left/right one (the next biome's ground)."""
    cells = list(cells)
    lr, ud = borders(seed, x, y)
    if ud:
        row = 7 if ud[0] else 0
        for c in range(COLS):
            cells[row * COLS + c] = 5
    if lr:
        col = 9 if lr[0] else 0
        for r in range(ROWS):
            cells[r * COLS + col] = 4
    return cells


def region(seed, x, y):
    """Returns (biome, cells[80], carrot cell index)."""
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


def balloon(seed, x, y):
    """Adventure: the weapon balloon on this screen (while its carrot is still
    there), as (weapon 1-3, x pixel), or None."""
    import balance
    r = rng_for(seed, x, y, SALT_BALLOON)
    if r.next() % balance.BALLOON_ODDS:
        return None
    weapon = 1 + r.next() % 3
    return weapon, 16 + (r.next() & 127)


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

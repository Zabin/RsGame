"""
art.py - every picture in the game, as text, plus the colour palettes.

Pixels are written as the digits 0-3 (an index into the tile's palette).
'.' also means 0. For sprites, 0 is see-through.

Tile numbers (one shared $8000 block for background and sprites):
    0          blank
    1-10       digits 0-9
    11-36      letters A-Z
    37         dot (.)
    38-39      HUD carrot icon (top, bottom)
    40-47      the title's mode pictures: heart (Cuddle), star (Adventure)
    48+        biome blocks: 48 + biome*16 + kind*4 + corner (TL, TR, BL, BR)
    192+       sprites (8x16 objects: even tile = top half, odd = bottom):
               bunny, carrot, critters (204+), icons (228+), boop puff (236)
"""

# ---------------------------------------------------------------- colours
def rgb(r, g, b):
    return r | g << 5 | b << 10


# Background palette 0 is the HUD/text, 5 is the HUD carrot.
PAL_TEXT = [rgb(31, 31, 29), rgb(22, 26, 31), rgb(10, 12, 20), rgb(3, 3, 8)]
PAL_HUD_CARROT = [rgb(31, 31, 29), rgb(31, 17, 3), rgb(8, 24, 6), rgb(12, 5, 2)]

# Sprite palettes: 0 the bunny, 1 the carrot.
PAL_BUNNY = [0, rgb(31, 31, 31), rgb(31, 17, 21), rgb(5, 4, 10)]
PAL_CARROT = [0, rgb(31, 17, 3), rgb(8, 24, 6), rgb(12, 5, 2)]
# 2 the critter of the biome (see CRITTER_PALS), 3 the little icons, 4 the boop puff.
PAL_ICONS = [0, rgb(31, 6, 8), rgb(31, 27, 4), rgb(8, 3, 4)]
PAL_PUFF = [0, rgb(31, 31, 31), rgb(20, 26, 31), rgb(8, 12, 22)]
PAL_BUNNY_BUBBLE = [0, rgb(26, 30, 31), rgb(31, 17, 21), rgb(6, 12, 26)]   # in a bubble: a blue outline
# the skill tree: locked (grey), power (pink), guard (blue), speed (green); ink is colour 3
PAL_TREE = [
    [rgb(31, 31, 29), rgb(26, 26, 26), rgb(22, 22, 22), rgb(17, 17, 18)],
    [rgb(31, 31, 29), rgb(31, 24, 25), rgb(31, 14, 18), rgb(24, 4, 10)],
    [rgb(31, 31, 29), rgb(24, 28, 31), rgb(12, 18, 31), rgb(4, 8, 24)],
    [rgb(31, 31, 29), rgb(24, 30, 22), rgb(12, 24, 10), rgb(3, 14, 4)],
]

# Background palettes 6 and 7: the two mode pictures on the title screen.
PAL_TITLE_HEART = [rgb(31, 31, 29), rgb(31, 6, 8), rgb(31, 20, 22), rgb(8, 3, 4)]
# The title's background tint: Cuddle (soft pink), Adventure (soft mint).
TITLE_TINTS = [rgb(31, 27, 28), rgb(26, 31, 27)]
PAL_TITLE_STAR = [rgb(31, 31, 29), rgb(31, 27, 4), rgb(31, 16, 2), rgb(10, 6, 2)]

# Biomes. Each has four kinds of block: 0 ground, 1 decoration (walkable),
# 2 and 3 obstacles. Each kind gets its own palette (BG palettes 1-4).
BIOMES = ['MEADOW', 'BEACH', 'FOREST', 'MOUNTAIN', 'LAKE', 'VILLAGE', 'CAVE', 'DESERT', 'CASTLE']

# One critter per biome, with its own sprite palette (1 body, 2 detail, 3 outline).
CRITTER_PALS = {
    'MEADOW': [0, rgb(31, 28, 6), rgb(31, 14, 2), rgb(10, 6, 2)],      # chick
    'BEACH': [0, rgb(31, 10, 6), rgb(31, 31, 31), rgb(10, 2, 2)],      # crab
    'FOREST': [0, rgb(18, 11, 6), rgb(30, 24, 17), rgb(6, 3, 2)],      # hedgehog
    'MOUNTAIN': [0, rgb(31, 31, 30), rgb(18, 17, 16), rgb(6, 5, 6)],   # goat
    'LAKE': [0, rgb(10, 26, 8), rgb(28, 30, 12), rgb(2, 8, 2)],        # frog
    'VILLAGE': [0, rgb(31, 18, 6), rgb(31, 30, 26), rgb(10, 4, 2)],    # cat
    'CAVE': [0, rgb(26, 18, 31), rgb(31, 24, 26), rgb(6, 2, 9)],       # bat
    'DESERT': [0, rgb(12, 22, 10), rgb(24, 18, 10), rgb(4, 8, 3)],     # tortoise
    'CASTLE': [0, rgb(27, 19, 12), rgb(31, 20, 22), rgb(8, 4, 2)],     # mouse
}

BIOME_PALS = {
    'MEADOW': [
        [rgb(17, 28, 10), rgb(12, 23, 7), rgb(7, 16, 4), rgb(3, 8, 2)],      # grass
        [rgb(17, 28, 10), rgb(31, 31, 31), rgb(31, 26, 4), rgb(3, 8, 2)],    # daisy
        [rgb(17, 28, 10), rgb(9, 22, 6), rgb(14, 8, 3), rgb(3, 8, 2)],       # tree
        [rgb(17, 28, 10), rgb(12, 24, 8), rgb(31, 14, 18), rgb(3, 8, 2)],    # berry bush
    ],
    'BEACH': [
        [rgb(31, 27, 17), rgb(28, 23, 13), rgb(22, 17, 9), rgb(10, 7, 3)],   # sand
        [rgb(31, 27, 17), rgb(31, 18, 20), rgb(31, 31, 31), rgb(14, 6, 8)],  # shell
        [rgb(31, 27, 17), rgb(9, 22, 6), rgb(18, 11, 4), rgb(5, 8, 2)],      # palm
        [rgb(31, 27, 17), rgb(10, 20, 31), rgb(24, 29, 31), rgb(4, 8, 20)],  # pool
    ],
    'FOREST': [
        [rgb(9, 19, 7), rgb(6, 15, 5), rgb(13, 11, 5), rgb(2, 6, 2)],        # moss
        [rgb(9, 19, 7), rgb(29, 6, 4), rgb(31, 31, 31), rgb(9, 4, 2)],       # mushroom
        [rgb(9, 19, 7), rgb(4, 14, 7), rgb(12, 7, 3), rgb(1, 5, 2)],         # pine
        [rgb(9, 19, 7), rgb(19, 19, 19), rgb(12, 12, 13), rgb(4, 4, 6)],     # rock
    ],
    'MOUNTAIN': [
        [rgb(20, 22, 18), rgb(16, 18, 15), rgb(12, 13, 12), rgb(5, 6, 6)],   # gravel
        [rgb(20, 22, 18), rgb(31, 31, 31), rgb(29, 24, 6), rgb(5, 6, 6)],    # edelweiss
        [rgb(20, 22, 18), rgb(15, 15, 16), rgb(10, 10, 11), rgb(4, 4, 5)],   # boulder
        [rgb(20, 22, 18), rgb(13, 12, 14), rgb(31, 31, 31), rgb(4, 4, 6)],   # snowy peak
    ],
    'LAKE': [
        [rgb(14, 26, 12), rgb(10, 21, 9), rgb(18, 29, 16), rgb(3, 9, 3)],    # shore grass
        [rgb(14, 26, 12), rgb(8, 18, 6), rgb(16, 9, 4), rgb(3, 9, 3)],       # cattails
        [rgb(14, 26, 12), rgb(8, 16, 30), rgb(18, 26, 31), rgb(3, 6, 18)],   # water
        [rgb(14, 26, 12), rgb(12, 22, 8), rgb(13, 8, 4), rgb(3, 9, 3)],      # willow
    ],
    'VILLAGE': [
        [rgb(26, 23, 18), rgb(22, 19, 14), rgb(29, 27, 22), rgb(9, 7, 5)],   # cobbles
        [rgb(26, 23, 18), rgb(29, 10, 10), rgb(20, 11, 5), rgb(9, 5, 3)],    # flower pot
        [rgb(26, 23, 18), rgb(31, 28, 22), rgb(26, 8, 6), rgb(9, 4, 3)],     # cottage
        [rgb(26, 23, 18), rgb(22, 15, 8), rgb(16, 10, 5), rgb(8, 5, 2)],     # fence
    ],
    'CAVE': [
        [rgb(8, 7, 11), rgb(11, 10, 15), rgb(6, 5, 8), rgb(2, 2, 4)],        # cave floor
        [rgb(8, 7, 11), rgb(10, 28, 31), rgb(26, 31, 31), rgb(2, 2, 4)],     # glow crystal
        [rgb(8, 7, 11), rgb(16, 13, 18), rgb(11, 9, 13), rgb(2, 2, 4)],      # stalagmite
        [rgb(8, 7, 11), rgb(24, 10, 28), rgb(30, 22, 31), rgb(4, 1, 6)],     # crystal cluster
    ],
    'DESERT': [
        [rgb(30, 24, 13), rgb(27, 20, 10), rgb(31, 28, 18), rgb(12, 8, 3)],  # sand
        [rgb(30, 24, 13), rgb(31, 12, 16), rgb(10, 20, 8), rgb(12, 8, 3)],   # desert flower
        [rgb(30, 24, 13), rgb(9, 21, 9), rgb(14, 26, 12), rgb(2, 8, 3)],     # cactus
        [rgb(30, 24, 13), rgb(26, 14, 8), rgb(20, 10, 6), rgb(9, 4, 2)],     # sandstone
    ],
    'CASTLE': [
        [rgb(18, 18, 20), rgb(14, 14, 16), rgb(21, 21, 23), rgb(6, 6, 8)],   # flagstones
        [rgb(18, 18, 20), rgb(26, 6, 8), rgb(31, 26, 6), rgb(6, 3, 4)],      # rug
        [rgb(18, 18, 20), rgb(24, 24, 26), rgb(12, 12, 14), rgb(4, 4, 6)],   # tower
        [rgb(18, 18, 20), rgb(20, 12, 6), rgb(14, 8, 4), rgb(6, 3, 2)],      # barrel
    ],
}

# ---------------------------------------------------------------- font
FONT = {
    '0': '01110 10001 10011 10101 11001 10001 01110',
    '1': '00100 01100 00100 00100 00100 00100 01110',
    '2': '01110 10001 00001 00010 00100 01000 11111',
    '3': '11110 00001 00001 01110 00001 00001 11110',
    '4': '00010 00110 01010 10010 11111 00010 00010',
    '5': '11111 10000 11110 00001 00001 10001 01110',
    '6': '00110 01000 10000 11110 10001 10001 01110',
    '7': '11111 00001 00010 00100 01000 01000 01000',
    '8': '01110 10001 10001 01110 10001 10001 01110',
    '9': '01110 10001 10001 01111 00001 00010 01100',
    'A': '01110 10001 10001 11111 10001 10001 10001',
    'B': '11110 10001 10001 11110 10001 10001 11110',
    'C': '01110 10001 10000 10000 10000 10001 01110',
    'D': '11100 10010 10001 10001 10001 10010 11100',
    'E': '11111 10000 10000 11110 10000 10000 11111',
    'F': '11111 10000 10000 11110 10000 10000 10000',
    'G': '01110 10001 10000 10111 10001 10001 01111',
    'H': '10001 10001 10001 11111 10001 10001 10001',
    'I': '01110 00100 00100 00100 00100 00100 01110',
    'J': '00111 00010 00010 00010 00010 10010 01100',
    'K': '10001 10010 10100 11000 10100 10010 10001',
    'L': '10000 10000 10000 10000 10000 10000 11111',
    'M': '10001 11011 10101 10101 10001 10001 10001',
    'N': '10001 10001 11001 10101 10011 10001 10001',
    'O': '01110 10001 10001 10001 10001 10001 01110',
    'P': '11110 10001 10001 11110 10000 10000 10000',
    'Q': '01110 10001 10001 10001 10101 10010 01101',
    'R': '11110 10001 10001 11110 10100 10010 10001',
    'S': '01111 10000 10000 01110 00001 00001 11110',
    'T': '11111 00100 00100 00100 00100 00100 00100',
    'U': '10001 10001 10001 10001 10001 10001 01110',
    'V': '10001 10001 10001 10001 10001 01010 00100',
    'W': '10001 10001 10001 10101 10101 10101 01010',
    'X': '10001 10001 01010 00100 01010 10001 10001',
    'Y': '10001 10001 01010 00100 00100 00100 00100',
    'Z': '11111 00001 00010 00100 01000 10000 11111',
    '.': '00000 00000 00000 00000 00000 01100 01100',
    '+': '00000 00100 00100 11111 00100 00100 00000',
}
CHARS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.'
EXTRA_CHARS = {'+': 89}          # characters outside the main font block
MARK_TILE = 90                   # the skill tree: points at the weapon in use
SKILL_ICONS = 91                 # the skill tree: a little picture per skill (91-99)


def char_tile(ch):
    """Tile number for a character (space is the blank tile)."""
    if ch == ' ':
        return 0
    if ch in EXTRA_CHARS:
        return EXTRA_CHARS[ch]
    return 1 + CHARS.index(ch)


def font_tile(ch):
    rows = FONT[ch].split()
    grid = ['.' + r.replace('0', '.').replace('1', '3') + '..' for r in rows] + ['.' * 8]
    return grid


# ---------------------------------------------------------------- shapes
class Canvas:
    """A 16x16 drawing surface with a few chunky shapes and an auto-outline."""

    def __init__(self, fill=0, w=16, h=16):
        self.w, self.h = w, h
        self.p = [[fill] * w for _ in range(h)]
        self.shape = [[False] * w for _ in range(h)]

    def dot(self, x, y, c, solid=True):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c
            if solid:
                self.shape[y][x] = True

    def disc(self, cx, cy, r, c):
        for y in range(self.h):
            for x in range(self.w):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.dot(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(self.h):
            for x in range(self.w):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.dot(x, y, c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.dot(x, y, c)

    def outline(self, c=3):
        """Colour every shape pixel that touches a non-shape pixel."""
        edge = []
        for y in range(self.h):
            for x in range(self.w):
                if not self.shape[y][x]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < self.w and 0 <= ny < self.h) or not self.shape[ny][nx]:
                        edge.append((x, y))
                        break
        for x, y in edge:
            self.p[y][x] = c

    def rows(self):
        return [''.join(str(v) for v in row) for row in self.p]


def sprinkle(c, spots, col):
    for x, y in spots:
        c.dot(x, y, col, solid=False)


# Ground textures: a few tufts or specks on a flat colour.
def meadow_ground():
    c = Canvas(0)
    sprinkle(c, [(2, 3), (3, 2), (4, 3), (11, 9), (12, 8), (13, 9), (6, 13), (7, 12), (8, 13)], 1)
    return c.rows()


def beach_ground():
    c = Canvas(0)
    sprinkle(c, [(3, 3), (10, 5), (6, 10), (13, 12), (1, 14), (12, 1)], 1)
    sprinkle(c, [(4, 3), (11, 5), (7, 10)], 2)
    return c.rows()


def forest_ground():
    c = Canvas(0)
    sprinkle(c, [(2, 2), (3, 2), (9, 6), (10, 6), (11, 7), (4, 11), (5, 12), (13, 13), (14, 13)], 1)
    sprinkle(c, [(7, 3), (12, 10)], 2)
    return c.rows()


def daisy():
    c = Canvas(0)
    for cx, cy in ((5, 5), (11, 10)):
        for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            c.dot(cx + dx, cy + dy, 1)
        c.dot(cx, cy, 2)
    return c.rows()


def shell():
    c = Canvas(0)
    c.ellipse(7.5, 8.5, 5, 4, 1)
    for x in (5, 7, 9):
        for y in range(6, 12):
            c.dot(x, y, 2)
    c.outline(3)
    return c.rows()


def mushroom():
    c = Canvas(0)
    c.rect(6, 9, 9, 14, 2)
    c.ellipse(7.5, 7, 6, 4, 1)
    c.rect(1, 8, 14, 8, 1)
    for x, y in ((5, 5), (10, 6), (7, 7)):
        c.dot(x, y, 2)
    c.outline(3)
    return c.rows()


def round_tree():
    c = Canvas(0)
    c.rect(6, 10, 9, 15, 2)
    c.disc(7.5, 6.5, 6.5, 1)
    c.outline(3)
    return c.rows()


def berry_bush():
    c = Canvas(0)
    c.ellipse(7.5, 9, 7.5, 6, 1)
    c.outline(3)
    for x, y in ((4, 7), (9, 6), (11, 10), (6, 11)):
        c.dot(x, y, 2, solid=False)
    return c.rows()


def palm():
    c = Canvas(0)
    c.rect(7, 6, 8, 15, 2)
    c.ellipse(7.5, 4, 7.5, 2.5, 1)
    c.ellipse(3, 6, 3, 2, 1)
    c.ellipse(12, 6, 3, 2, 1)
    c.outline(3)
    return c.rows()


def pool():
    c = Canvas(0)
    c.ellipse(7.5, 7.5, 7.6, 7.6, 1)
    c.outline(3)
    sprinkle(c, [(4, 5), (5, 5), (6, 5), (9, 10), (10, 10), (11, 10)], 2)
    return c.rows()


def pine():
    c = Canvas(0)
    c.rect(7, 12, 8, 15, 2)
    for y in range(0, 13):
        half = 1 + y * 7 // 12
        c.rect(8 - half, y, 7 + half, y, 1)
    c.outline(3)
    return c.rows()


def rock():
    c = Canvas(0)
    c.ellipse(7.5, 9, 7.2, 6, 1)
    c.outline(3)
    sprinkle(c, [(9, 10), (10, 10), (10, 11), (11, 11), (4, 12), (5, 12)], 2)
    return c.rows()


# ---------------------------------------------------------------- critters
def chick(step):
    c = Canvas(0)
    c.disc(7, 10, 5, 1)                 # body
    c.disc(9, 5, 3.5, 1)                # head
    c.rect(2, 8, 3, 9, 1)               # tail
    c.outline(3)
    c.dot(13, 5, 2)                     # beak
    c.dot(14, 5, 2)
    c.dot(13, 6, 2)
    c.dot(10, 4, 3, solid=False)        # eye
    c.dot(5, 10, 2, solid=False)        # wing
    c.dot(6, 11, 2, solid=False)
    c.dot(7, 11, 2, solid=False)
    feet = [(5, 15), (6, 15), (9, 15), (10, 15)] if step == 0 else [(4, 15), (5, 15), (10, 15), (11, 15)]
    for x, y in feet:
        c.dot(x, y, 2)
    return c.rows()


def crab(step):
    c = Canvas(0)
    c.ellipse(7.5, 10, 6, 3.6, 1)       # shell
    c.disc(2, 6, 2, 1)                  # claws
    c.disc(13, 6, 2, 1)
    c.rect(2, 7, 2, 9, 1)
    c.rect(13, 7, 13, 9, 1)
    c.rect(5, 5, 5, 7, 1)               # eye stalks
    c.rect(10, 5, 10, 7, 1)
    c.outline(3)
    c.dot(5, 4, 2)
    c.dot(10, 4, 2)
    c.dot(5, 4, 3, solid=False)
    c.dot(10, 4, 3, solid=False)
    legs = [(3, 14), (5, 15), (10, 15), (12, 14)] if step == 0 else [(2, 14), (4, 15), (11, 15), (13, 14)]
    for x, y in legs:
        c.dot(x, y, 3)
    c.dot(7, 10, 3, solid=False)        # smile
    c.dot(8, 10, 3, solid=False)
    return c.rows()


def hedgehog(step):
    c = Canvas(0)
    c.ellipse(7, 10, 6, 4.5, 2)         # face and belly
    c.ellipse(6, 9, 5.5, 4.5, 1)        # spines
    for x, y in ((2, 5), (5, 4), (8, 4), (1, 8), (11, 5)):
        c.dot(x, y, 1)
    c.rect(11, 9, 14, 11, 2)            # snout
    c.outline(3)
    c.dot(14, 10, 3)                    # nose
    c.dot(11, 8, 3, solid=False)        # eye
    feet = [(4, 15), (9, 15)] if step == 0 else [(3, 15), (10, 15)]
    for x, y in feet:
        c.dot(x, y, 3)
        c.dot(x + 1, y, 3)
    for x, y in ((4, 7), (7, 6), (5, 10), (8, 9)):
        c.dot(x, y, 3, solid=False)     # spine marks
    return c.rows()


def goat(step):
    c = Canvas(0)
    c.ellipse(7, 10, 5.5, 3.5, 1)       # body
    c.disc(12, 6, 2.5, 1)               # head
    c.outline(3)
    c.dot(11, 2, 2)                     # horns
    c.dot(12, 2, 2)
    c.dot(10, 3, 2)
    c.dot(13, 6, 3, solid=False)        # eye
    c.dot(14, 8, 2)                     # beard
    legs = [(4, 14), (4, 15), (10, 14), (10, 15)] if step == 0 else [(3, 14), (3, 15), (11, 14), (11, 15)]
    for x, y in legs:
        c.dot(x, y, 3)
    return c.rows()


def frog(step):
    c = Canvas(0)
    c.ellipse(7.5, 10, 6.5, 4.5, 1)
    c.disc(4.5, 5.5, 2, 1)
    c.disc(10.5, 5.5, 2, 1)
    c.outline(3)
    c.dot(4, 5, 3, solid=False)
    c.dot(10, 5, 3, solid=False)
    c.rect(5, 10, 10, 10, 3)            # smile
    c.rect(5, 12, 10, 13, 2)            # belly
    feet = [(2, 15), (3, 15), (12, 15), (13, 15)] if step == 0 else [(1, 15), (2, 15), (13, 15), (14, 15)]
    for x, y in feet:
        c.dot(x, y, 1)
    return c.rows()


def cat(step):
    c = Canvas(0)
    c.ellipse(6.5, 11, 5, 3.5, 1)       # body
    c.disc(11, 7, 3, 1)                 # head
    c.dot(9, 3, 1)                      # ears
    c.dot(9, 4, 1)
    c.dot(13, 3, 1)
    c.dot(13, 4, 1)
    c.rect(1, 6, 1, 10, 1)              # tail
    c.outline(3)
    c.dot(12, 7, 3, solid=False)
    c.dot(10, 7, 3, solid=False)
    c.rect(4, 12, 8, 12, 2)
    feet = [(3, 15), (9, 15)] if step == 0 else [(2, 15), (10, 15)]
    for x, y in feet:
        c.dot(x, y, 3)
        c.dot(x + 1, y, 3)
    return c.rows()


def bat(step):
    c = Canvas(0)
    c.disc(7.5, 9, 3, 1)                # body
    if step == 0:
        c.ellipse(3, 7, 3, 2, 1)        # wings up
        c.ellipse(12, 7, 3, 2, 1)
    else:
        c.ellipse(3, 11, 3, 2, 1)       # wings down
        c.ellipse(12, 11, 3, 2, 1)
    c.dot(6, 5, 1)                      # ears
    c.dot(9, 5, 1)
    c.outline(3)
    c.dot(6, 8, 2, solid=False)
    c.dot(9, 8, 2, solid=False)
    return c.rows()


def tortoise(step):
    c = Canvas(0)
    c.ellipse(7, 9, 5.5, 4.5, 2)        # shell
    c.disc(13, 10, 2, 1)                # head
    c.outline(3)
    for x, y in ((5, 7), (8, 7), (6, 10), (9, 10)):
        c.dot(x, y, 3, solid=False)
    c.dot(13, 9, 3, solid=False)
    legs = [(3, 14), (10, 14)] if step == 0 else [(2, 14), (11, 14)]
    for x, y in legs:
        c.rect(x, y, x + 1, y + 1, 1)
    return c.rows()


def mouse(step):
    c = Canvas(0)
    c.ellipse(7, 11, 5, 3.5, 1)
    c.disc(12, 9, 2.5, 1)
    c.disc(10, 5, 2, 2)                 # ear
    c.outline(3)
    c.dot(10, 5, 2)
    c.dot(13, 8, 3, solid=False)        # eye
    c.dot(15, 9, 2)                     # nose
    for x in range(0, 3):               # tail
        c.dot(x, 10 + (x % 2), 3)
    feet = [(4, 15), (9, 15)] if step == 0 else [(3, 15), (10, 15)]
    for x, y in feet:
        c.dot(x, y, 3)
    return c.rows()


CRITTER_ART = {'MEADOW': chick, 'BEACH': crab, 'FOREST': hedgehog, 'MOUNTAIN': goat,
               'LAKE': frog, 'VILLAGE': cat, 'CAVE': bat, 'DESERT': tortoise, 'CASTLE': mouse}

# 8x16 icons that float over a critter (and the title arrow).
ICON_HEART = [
    '........', '........', '.33.33..', '3113113.', '3111113.', '3111113.',
    '.31113..', '..313...', '...3....', '........', '........', '........',
    '........', '........', '........', '........',
]
ICON_WARN = [
    '..333...', '.32223..', '.32223..', '.32223..', '.32223..', '.32223..',
    '..323...', '..323...', '...3....', '..333...', '.32223..', '..333...',
    '........', '........', '........', '........',
]
ICON_STAR = [
    '...3....', '..323...', '3332333.', '3222223.', '.32223..', '.32323..',
    '.33.33..', '........', '........', '........', '........', '........',
    '........', '........', '........', '........',
]
ICON_ARROW = [
    '........', '........', '........', '........', '3333333.', '3222223.',
    '.32223..', '.32223..', '..323...', '..323...', '...3....', '........',
    '........', '........', '........', '........',
]


def puff():
    c = Canvas(0)
    c.disc(5, 8, 4, 1)
    c.disc(10, 6, 3.5, 1)
    c.disc(11, 11, 3.5, 2)
    c.outline(3)
    return c.rows()


def big_heart():
    c = Canvas(0)
    c.disc(4.5, 5.5, 3.6, 1)
    c.disc(10.5, 5.5, 3.6, 1)
    for y in range(6, 15):
        half = (14 - y) * 6 // 8
        c.rect(7 - half, y, 8 + half, y, 1)
    c.outline(3)
    c.dot(4, 4, 2, solid=False)
    c.dot(5, 4, 2, solid=False)
    c.dot(4, 5, 2, solid=False)
    return c.rows()


def big_star():
    return [
        '................',
        '.......33.......',
        '......3113......',
        '......3113......',
        '.....311113.....',
        '3333331111333333',
        '3111111221111113',
        '.31111122111113.',
        '..311111111113..',
        '...3111111113...',
        '...3111111113...',
        '..311113311113..',
        '..31113..31113..',
        '.31113....31113.',
        '.3333......3333.',
        '................',
    ]


# More biomes. Each function draws one 16x16 block with colours 0-3.
def mountain_ground():
    c = Canvas(0)
    sprinkle(c, [(2, 2), (9, 4), (13, 9), (5, 11), (11, 14), (1, 8)], 1)
    sprinkle(c, [(3, 2), (10, 4), (6, 11), (12, 14)], 2)
    return c.rows()


def edelweiss():
    c = Canvas(0)
    for cx, cy in ((5, 6), (11, 11)):
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -2), (0, 2)):
            c.dot(cx + dx, cy + dy, 1)
        c.dot(cx, cy, 2)
    return c.rows()


def boulder():
    c = Canvas(0)
    c.ellipse(7.5, 9, 7.3, 6.2, 1)
    c.outline(3)
    sprinkle(c, [(4, 6), (5, 6), (4, 7), (10, 11), (11, 11), (11, 12), (6, 12)], 2)
    return c.rows()


def snowy_peak():
    c = Canvas(0)
    for y in range(1, 16):
        half = y * 8 // 15
        c.rect(8 - half, y, 7 + half, y, 1)
    c.outline(3)
    for y in range(2, 7):
        half = y * 8 // 15 - 1
        for x in range(8 - half, 8 + half):
            c.dot(x, y, 2, solid=False)
    c.dot(6, 7, 2, solid=False)
    c.dot(9, 7, 2, solid=False)
    return c.rows()


def shore_ground():
    c = Canvas(0)
    sprinkle(c, [(2, 3), (3, 2), (12, 6), (13, 5), (6, 12), (7, 11)], 1)
    sprinkle(c, [(9, 9), (4, 7)], 2)
    return c.rows()


def cattails():
    c = Canvas(0)
    for x, top in ((4, 4), (8, 2), (11, 5)):
        c.rect(x, top + 3, x, 14, 1)
        c.rect(x, top, x + 1, top + 2, 2)
    c.rect(3, 14, 12, 14, 1)
    return c.rows()


def water():
    c = Canvas(0)
    c.rect(0, 1, 15, 15, 1)
    c.rect(1, 0, 14, 15, 1)
    c.outline(3)
    sprinkle(c, [(3, 4), (4, 4), (5, 4), (9, 9), (10, 9), (11, 9), (5, 12), (6, 12)], 2)
    return c.rows()


def willow():
    c = Canvas(0)
    c.rect(7, 9, 8, 15, 2)
    c.ellipse(7.5, 6, 7, 5.5, 1)
    c.rect(1, 6, 2, 12, 1)
    c.rect(13, 6, 14, 12, 1)
    c.outline(3)
    for x in (4, 7, 10):
        c.dot(x, 9, 3, solid=False)
        c.dot(x, 10, 3, solid=False)
    return c.rows()


def cobbles():
    c = Canvas(0)
    for y in (3, 11):
        c.rect(0, y, 15, y, 1)
    for x, y0 in ((4, 0), (12, 0), (8, 4), (0, 4), (4, 12), (12, 12)):
        c.rect(x, y0, x, y0 + 2 if y0 != 4 else y0 + 6, 1)
    sprinkle(c, [(2, 1), (10, 6), (6, 9), (14, 14)], 2)
    return c.rows()


def flower_pot():
    c = Canvas(0)
    c.rect(5, 10, 10, 14, 2)
    c.rect(4, 9, 11, 9, 2)
    c.disc(5, 6, 2, 1)
    c.disc(10, 6, 2, 1)
    c.disc(7.5, 4, 2, 1)
    c.outline(3)
    return c.rows()


def cottage():
    c = Canvas(0)
    c.rect(2, 8, 13, 15, 1)
    for y in range(1, 8):
        half = 2 + y
        c.rect(8 - half, y, 7 + half, y, 2)
    c.outline(3)
    c.rect(7, 11, 8, 14, 3)         # door
    c.dot(4, 10, 3, solid=False)    # window
    c.dot(11, 10, 3, solid=False)
    return c.rows()


def fence():
    c = Canvas(0)
    for x in (1, 7, 13):
        c.rect(x, 4, x + 1, 14, 1)
    c.rect(0, 6, 15, 7, 2)
    c.rect(0, 11, 15, 12, 2)
    c.outline(3)
    return c.rows()


def cave_ground():
    c = Canvas(0)
    sprinkle(c, [(3, 3), (4, 3), (11, 7), (12, 8), (6, 12), (13, 13)], 1)
    sprinkle(c, [(8, 1), (1, 10), (10, 14)], 2)
    return c.rows()


def glow_crystal():
    c = Canvas(0)
    for x0, top in ((4, 8), (7, 5), (10, 9)):
        c.rect(x0, top + 1, x0 + 2, 13, 1)
        c.dot(x0 + 1, top, 1)
    c.rect(3, 14, 13, 14, 3)
    for x0, top in ((4, 8), (7, 5), (10, 9)):
        c.rect(x0 + 1, top + 1, x0 + 1, top + 3, 2)
    return c.rows()


def stalagmite():
    c = Canvas(0)
    for y in range(1, 16):
        half = 1 + y * 6 // 15
        c.rect(8 - half, y, 7 + half, y, 1)
    c.outline(3)
    sprinkle(c, [(6, 8), (6, 9), (9, 12), (9, 13)], 2)
    return c.rows()


def crystal_cluster():
    c = Canvas(0)
    for x0, top in ((2, 6), (6, 1), (11, 4)):
        c.rect(x0, top + 2, x0 + 3, 15, 1)
        c.rect(x0 + 1, top, x0 + 2, top + 1, 1)
    c.outline(3)
    for x0, top in ((2, 6), (6, 1), (11, 4)):
        c.rect(x0 + 1, top + 2, x0 + 1, top + 5, 2)
    return c.rows()


def desert_ground():
    c = Canvas(0)
    for x in range(2, 7):
        c.dot(x, 4 + (x % 2), 1, solid=False)
    for x in range(9, 14):
        c.dot(x, 11 + (x % 2), 1, solid=False)
    sprinkle(c, [(12, 2), (3, 13)], 2)
    return c.rows()


def desert_flower():
    c = Canvas(0)
    c.rect(7, 8, 7, 13, 2)
    c.dot(6, 11, 2)
    c.dot(8, 10, 2)
    for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
        c.dot(7 + dx, 6 + dy, 1)
    return c.rows()


def cactus():
    c = Canvas(0)
    c.rect(6, 1, 9, 15, 1)
    c.rect(2, 5, 3, 9, 1)
    c.rect(2, 9, 6, 10, 1)
    c.rect(12, 3, 13, 7, 1)
    c.rect(9, 7, 13, 8, 1)
    c.outline(3)
    sprinkle(c, [(7, 4), (8, 8), (7, 12)], 2)
    return c.rows()


def sandstone():
    c = Canvas(0)
    c.rect(1, 4, 14, 15, 1)
    c.rect(3, 2, 12, 3, 1)
    c.outline(3)
    c.rect(2, 8, 13, 8, 2)
    c.rect(2, 12, 13, 12, 2)
    return c.rows()


def flagstones():
    c = Canvas(0)
    c.rect(0, 7, 15, 7, 1)
    c.rect(0, 15, 15, 15, 1)
    c.rect(7, 0, 7, 6, 1)
    c.rect(3, 8, 3, 14, 1)
    c.rect(11, 8, 11, 14, 1)
    sprinkle(c, [(2, 2), (13, 4), (7, 11)], 2)
    return c.rows()


def rug():
    c = Canvas(0)
    c.rect(2, 3, 13, 12, 1)
    c.rect(4, 5, 11, 10, 2)
    c.rect(5, 6, 10, 9, 1)
    return c.rows()


def tower():
    c = Canvas(0)
    c.rect(1, 3, 14, 15, 1)
    for x in (1, 6, 11):
        c.rect(x, 0, x + 3, 2, 1)
    c.outline(3)
    for y in (7, 11):
        c.rect(2, y, 13, y, 2)
    c.rect(7, 4, 8, 6, 3)
    return c.rows()


def barrel():
    c = Canvas(0)
    c.ellipse(7.5, 8.5, 6, 7, 1)
    c.outline(3)
    for y in (4, 8, 12):
        for x in range(3, 13):
            c.dot(x, y, 2, solid=False)
    return c.rows()


BIOME_ART = {
    'MEADOW': [meadow_ground, daisy, round_tree, berry_bush],
    'BEACH': [beach_ground, shell, palm, pool],
    'FOREST': [forest_ground, mushroom, pine, rock],
    'MOUNTAIN': [mountain_ground, edelweiss, boulder, snowy_peak],
    'LAKE': [shore_ground, cattails, water, willow],
    'VILLAGE': [cobbles, flower_pot, cottage, fence],
    'CAVE': [cave_ground, glow_crystal, stalagmite, crystal_cluster],
    'DESERT': [desert_ground, desert_flower, cactus, sandstone],
    'CASTLE': [flagstones, rug, tower, barrel],
}

# ---------------------------------------------------------------- sprites
BUNNY_A = [  # facing right, feet together
    '................',
    '.....33.33......',
    '....3123123.....',
    '....3123123.....',
    '....3123123.....',
    '.....31313......',
    '....3111113.....',
    '...311111313....',
    '...311111111333.',
    '..33111111112213',
    '.3111111111111 3',
    '.311111111111133',
    '..31111111113...',
    '..311113111113..',
    '..31113.31113...',
    '...333...333....',
]
BUNNY_B = [  # facing right, mid hop
    '................',
    '......33.33.....',
    '.....3123123....',
    '.....3123123....',
    '.....3123123....',
    '......31313.....',
    '.....3111113....',
    '....311111313...',
    '....311111111333',
    '..33111111112213',
    '.3111111111111 3',
    '.311111111111133',
    '..311111111113..',
    '.311113..31113..',
    '.3333.....3333..',
    '................',
]
CARROT = [
    '.....2..2.......',
    '....2.22.2......',
    '.....2222.......',
    '...3322223......',
    '..3111111113....',
    '..3111111113....',
    '..31111311113...',
    '...3111111113...',
    '...311131113....',
    '....3111113.....',
    '....3111113.....',
    '.....313113.....',
    '.....31113......',
    '......313.......',
    '......33........',
    '................',
]
HUD_CARROT = [
    '..2.2...',
    '...22...',
    '..3223..',
    '.311113.',
    '.311113.',
    '.311113.',
    '..3113..',
    '..3113..',
    '..3113..',
    '...33...',
    '...3....',
    '........',
    '........',
    '........',
    '........',
    '........',
]

SPR_BUNNY_A = 192
SPR_BUNNY_B = 196
SPR_CARROT = 200
SPR_CRITTER = 204        # + frame * 4; the current biome's critter is copied here
SPR_TREASURE = 216       # ... and, after its three frames, the treasure of its room below
SPR_BURROW = 220         # a burrow, and the way up in the room below
SPR_HEART = 228
SPR_WARN = 230
SPR_STAR = 232
SPR_ARROW = 234
SPR_PUFF = 236
BG_HEART = 40            # the title's mode pictures (4 background tiles each)
BG_STAR = 44
BLOCK_TILES = 48         # the current biome's 16 block tiles are copied here
FRINGE_TILES = 64        # the next biome's ground at a border: 64-67 left/right, 68-71 up/down
MAP_TILES = 72           # the map screen: a 16x16 square in colour 1, 2 and 3
ALBUM_TILES = 100        # the treasure album: each biome's treasure (4 tiles each), then the "?"
GARDEN_TILES = 140       # the family garden's flowers: 7 blocks, drawn as kinds 23-29
GARDEN_KIND = 23         # sprout, then flower and bloom for players 1, 2 and 3
GUEST_TILES = 168        # home: two walking frames for each of three visitors, copied in
SPR_ZZZ = 252            # a critter dozing at night
SPR_CROWN = 254          # for whoever has every treasure, ribbon and bloom
RIBBON_TILE = 227        # album: the ribbon a sleepy giant leaves
MAP_BURROW = 224         # the map: a corner with a burrow, for map colours 1, 2 and 3
MAP_WALLS = GARDEN_TILES  # the map borrows the garden's tiles for the world maze's walls:
                         # per map colour, the top-right with a wall on its right, the bottom-left
                         # with one below, the bottom-right with one right, below, or both
HUD_STAR = 84            # Adventure HUD: the level star (top, bottom), a bubble
HUD_BUBBLE = 86
PIP_FULL = 87            # the skill tree's rank pips
PIP_EMPTY = 88
SPR_SHOT = 240           # the wand's soap bubble
SPR_BALLOON = 242        # a balloon with a star
SPR_CAPSULE = 244        # the star in a little gift box
SPR_SEED = 246           # PUFF's dandelion seed
SPR_FIZZ = 248           # FIZZ's little soda bubbles
SPR_ACORN = 250          # ACORN's acorn
SHOT_TILES = [SPR_SHOT, SPR_SEED, SPR_FIZZ, SPR_ACORN]
SHOT_ATTRS = [0x14, 0x14, 0x14, 0x11]    # palette 4 (bubbles) or 1 (the carrot's browns)

HUD_STAR_PIC = [
    '...33...', '...33...', '..3113..', '33311333', '31111113', '.311113.', '..3113..', '.311113.',
    '.31331..', '.3...3..', '........', '........', '........', '........', '........', '........',
]
HUD_BUBBLE_PIC = ['........', '..3333..', '.300113.', '.301113.', '.311113.', '.311113.', '..3333..', '........']
PIP_FULL_PIC = ['........', '..3333..', '.322333.', '.323333.', '.333333.', '.333333.', '..3333..', '........']
MARK_PIC = ['........', '....33..', '...313..', '..3113..', '.31113..', '..3113..', '...313..', '....33..']
PIP_EMPTY_PIC = ['........', '..1111..', '.1....1.', '.1....1.', '.1....1.', '.1....1.', '..1111..', '........']
SHOT_PIC = ['........', '..3333..', '.311223.', '.312223.', '.322223.', '.322223.', '..3333..', '........'] + ['........'] * 8
CROWN_PIC = ['3..3..3.', '3323233.', '3222223.', '3212123.', '3333333.'] + ['........'] * 3
RIBBON_PIC = ['..111...', '.11111..', '.11.11..', '.11111..', '..111...', '.11.11..', '.1...1..', '........']
ZZZ_PIC = ['33333...', '31113...', '33313...', '.3133333', '31133113', '33333313', '....3133', '....3111'] + \
          ['....3333'] + ['........'] * 7
SEED_PIC = ['.2.1.2..', '..212...', '2.111.2.', '.21312..', '2.111.2.', '..212...', '.2.3.2..', '...3....'] + ['........'] * 8
FIZZ_PIC = ['....33..', '...3113.', '...3123.', '.33.33..', '3113....', '3123..3.', '.33..313', '......3.'] + ['........'] * 8
ACORN_PIC = ['...2....', '..3333..', '.333333.', '.311113.', '.311113.', '..3113..', '...33...', '........'] + ['........'] * 8


# The skill tree: one 8x8 picture per skill, in the branch's colours.
SKILL_ICON_PICS = [
    ['.2.3.2..', '..232...', '2.333.2.', '.23132..', '2.333.2.', '..232...', '...3....', '...3....'],  # PUFF
    ['.....33.', '....3113', '.33.3123', '3113.33.', '3123....', '.33..33.', '....3113', '.....33.'],  # FIZZ
    ['...2....', '..3333..', '.333333.', '.311113.', '.311113.', '..3113..', '...33...', '........'],  # ACORN
    ['..3333..', '.311223.', '31122223', '31222223', '32222223', '32222223', '.322223.', '..3333..'],  # BUBBLE
    ['.33..33.', '3113.113', '31111113', '31131113', '.313331.', '..3131..', '...33...', '........'],  # MEND
    ['3..3..3.', '33.33.33', '.3.3..3.', '33333333', '32222223', '32222223', '33333333', '........'],  # THORNS
    ['........', '333..3..', '.....33.', '33333113', '.....33.', '333..3..', '........', '........'],  # ZOOM
    ['...33...', '..3113..', '.311113.', '3333333.', '..3113..', '..3113..', '..3333..', '........'],  # HOP
    ['33....33', '31....13', '31....13', '31....13', '.31..13.', '.311113.', '..3333..', '........'],  # MAGNET
]


STAR5 = {(3, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4), (2, 5), (4, 5)}


def balloon():
    """8x16: a round red balloon with a yellow star, and its string."""
    g = [['.'] * 8 for _ in range(16)]
    inside = {(x, y) for y in range(12) for x in range(8)
              if ((x - 3.5) / 3.9) ** 2 + ((y - 5.2) / 5.6) ** 2 <= 1}
    for x, y in inside:
        g[y][x] = '1'
    for x, y in inside:
        if any((x + dx, y + dy) not in inside for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            g[y][x] = '3'
    for x, y in STAR5:
        g[y][x] = '2'
    g[1][2] = '2'                    # a shine
    for y, x in ((11, 3), (12, 4), (13, 3), (14, 4), (15, 3)):
        g[y][x] = '3'
    return [''.join(r) for r in g]


def gift():
    """8x16: a star in a little yellow box with a red bow (a gift of stars)."""
    g = [['.'] * 8 for _ in range(16)]
    for y in range(5, 16):
        for x in range(8):
            edge = y in (5, 15) or x in (0, 7)
            g[y][x] = '3' if edge else '2'
    for x, y in STAR5:
        g[y + 6][x] = '1'
    for y, row in ((2, '.33..33.'), (3, '3113113.'), (4, '.33113..')):
        g[y] = list(row)
    return [''.join(r) for r in g]


# ---------------------------------------------------------------- encoding
def encode_tile(rows8):
    """8 rows of 8 digits -> 16 bytes of Game Boy 2bpp."""
    out = []
    for r in rows8:
        r = r.replace('.', '0').replace(' ', '0')
        lo = hi = 0
        for i, ch in enumerate(r[:8].ljust(8, '0')):
            v = int(ch)
            lo |= (v & 1) << (7 - i)
            hi |= (v >> 1) << (7 - i)
        out += [lo, hi]
    return out


def split16(rows):
    """16x16 picture -> 4 tiles in TL, TR, BL, BR order."""
    rows = [r.replace(' ', '0').ljust(16, '.') for r in rows]
    return [[r[x:x + 8] for r in rows[y:y + 8]] for y in (0, 8) for x in (0, 8)]


def sprite16(rows):
    """16x16 picture -> 4 tiles as two 8x16 objects: left top, left bottom, right top, right bottom."""
    tl, tr, bl, br = split16(rows)
    return [tl, bl, tr, br]


def tile_table():
    """Returns {tile number: 8 rows}."""
    t = {0: ['.' * 8] * 8}
    for ch in CHARS:
        t[char_tile(ch)] = font_tile(ch)
    hud = [r.ljust(8, '.') for r in HUD_CARROT]
    t[38], t[39] = hud[:8], hud[8:]
    # Only one biome's blocks and critter sit in VRAM at a time; the game copies
    # the current biome's tiles over these slots on entering a screen.
    for n, tile in enumerate(biome_tiles(BIOMES[0])):
        t[BLOCK_TILES + n] = tile
    for n, tile in enumerate(critter_tiles(BIOMES[0])):
        t[SPR_CRITTER + n] = tile
    pics = [(SPR_BUNNY_A, BUNNY_A), (SPR_BUNNY_B, BUNNY_B), (SPR_CARROT, CARROT), (SPR_PUFF, puff()),
            (SPR_BURROW, burrow())]
    for base, pic in pics:
        for i, tile in enumerate(sprite16(pic)):
            t[base + i] = tile
    for base, pic in ((SPR_HEART, ICON_HEART), (SPR_WARN, ICON_WARN), (SPR_STAR, ICON_STAR),
                      (SPR_ARROW, ICON_ARROW)):
        pic = [r.ljust(8, '.') for r in pic]
        t[base], t[base + 1] = pic[:8], pic[8:]
    star = [r.ljust(8, '.') for r in HUD_STAR_PIC]
    t[HUD_STAR], t[HUD_STAR + 1] = star[:8], star[8:]
    t[HUD_BUBBLE], t[PIP_FULL], t[PIP_EMPTY] = HUD_BUBBLE_PIC, PIP_FULL_PIC, PIP_EMPTY_PIC
    t[MARK_TILE] = MARK_PIC
    t[RIBBON_TILE] = RIBBON_PIC
    t[SPR_CROWN], t[SPR_CROWN + 1] = CROWN_PIC, ['........'] * 8
    for i, pic in enumerate(SKILL_ICON_PICS):
        t[SKILL_ICONS + i] = pic
    t[EXTRA_CHARS['+']] = font_tile('+')
    t[SPR_SHOT], t[SPR_SHOT + 1] = SHOT_PIC[:8], SHOT_PIC[8:]
    t[SPR_ZZZ], t[SPR_ZZZ + 1] = ZZZ_PIC[:8], ZZZ_PIC[8:]
    for base, pic in ((SPR_BALLOON, balloon()), (SPR_CAPSULE, gift()), (SPR_SEED, SEED_PIC),
                      (SPR_FIZZ, FIZZ_PIC), (SPR_ACORN, ACORN_PIC)):
        t[base], t[base + 1] = pic[:8], pic[8:]
    for colour in (1, 2, 3):
        for i, tile in enumerate(split16(map_square(colour))):
            t[MAP_TILES + (colour - 1) * 4 + i] = tile
        t[MAP_BURROW + colour - 1] = [r.replace('.', str(colour)) for r in MAP_HOLE]
    for base, pic in ((BG_HEART, big_heart()), (BG_STAR, big_star()),
                      *((ALBUM_TILES + 4 * i, album_picture(name)) for i, name in enumerate(BIOMES)),
                      (ALBUM_TILES + 4 * len(BIOMES), mystery()),
                      *((GARDEN_TILES + 4 * i, fn()) for i, fn in enumerate(GARDEN_ART))):
        for i, tile in enumerate(split16(pic)):
            t[base + i] = tile
    return t


# ---------------------------------------------------------------- the family garden
# On the home screen BG palette 2 (decorations) becomes the garden's, over the
# biome's ground: 1 pink, 2 yellow, 3 leaf green.
PAL_GARDEN = [rgb(31, 16, 21), rgb(31, 28, 5), rgb(3, 13, 4)]
MAP_HOLE = ['........', '........', '..0000..', '.000000.', '.000000.', '..0000..', '........', '........']


def _stem(c, x, y0, y1):
    c.rect(x, y0, x, y1, 3)
    c.dot(x - 1, y1 - 1, 3)
    c.dot(x - 2, y1 - 2, 3)
    c.dot(x + 1, y1 - 1, 3)
    c.dot(x + 2, y1 - 2, 3)


def sprout():
    c = Canvas(0)
    c.rect(7, 9, 7, 13, 3)
    for x, y in ((5, 8), (6, 8), (4, 7), (6, 9), (8, 8), (9, 7), (10, 6), (9, 8), (10, 7)):
        c.dot(x, y, 3)
    return c.rows()


def _daisy(c, x, y):
    for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (-1, -1), (1, 1), (-1, 1), (1, -1),
                   (-1, -2), (1, 2), (-2, 1), (2, -1)):
        c.dot(x + dx, y + dy, 1)
    c.disc(x, y, 1, 2)


def daisy_flower():
    c = Canvas(0)
    _stem(c, 7, 8, 14)
    _daisy(c, 7, 6)
    return c.rows()


def daisy_bloom():
    c = Canvas(0)
    for x, y in ((3, 9), (12, 9)):
        c.rect(x, y, x, 14, 3)
    _stem(c, 8, 6, 14)
    for x, y in ((8, 3), (3, 8), (12, 8)):
        _daisy(c, x, y)
    return c.rows()


def _tulip(c, x, y):
    c.rect(x - 2, y, x + 2, y + 3, 1)
    c.rect(x - 1, y + 4, x + 1, y + 4, 1)
    for dx in (-2, 0, 2):
        c.dot(x + dx, y - 1, 1)
    c.rect(x, y + 1, x, y + 3, 2)


def tulip_flower():
    c = Canvas(0)
    _stem(c, 7, 9, 14)
    _tulip(c, 7, 4)
    return c.rows()


def tulip_bloom():
    c = Canvas(0)
    for x in (3, 12):
        c.rect(x, 9, x, 14, 3)
    _stem(c, 8, 6, 14)
    for x, y in ((8, 2), (3, 6), (12, 6)):
        _tulip(c, x, y)
    return c.rows()


def _sun(c, x, y, r):
    c.disc(x, y, r, 2)
    for dx, dy in ((0, -r - 1), (0, r + 1), (-r - 1, 0), (r + 1, 0)):
        c.dot(round(x + dx), round(y + dy), 2)
    c.disc(x, y, r * 0.5, 3)


def sun_flower():
    c = Canvas(0)
    _stem(c, 7, 8, 14)
    _sun(c, 7, 5, 2.3)
    return c.rows()


def sun_bloom():
    c = Canvas(0)
    _stem(c, 7, 10, 15)
    _sun(c, 7, 6, 4.3)
    return c.rows()


GARDEN_ART = [sprout, daisy_flower, daisy_bloom, tulip_flower, tulip_bloom, sun_flower, sun_bloom]


# The map screen colours each nearby screen by its biome: biome b uses BG
# palette 1 + b // 3 and colour 1 + b % 3. Colour 0 is the grid line.
MAP_LINE = rgb(6, 6, 9)
MAP_PALS = [
    [MAP_LINE, rgb(17, 28, 10), rgb(30, 26, 16), rgb(7, 17, 6)],     # meadow, beach, forest
    [MAP_LINE, rgb(21, 22, 21), rgb(10, 18, 30), rgb(28, 20, 12)],   # mountain, lake, village
    [MAP_LINE, rgb(16, 9, 23), rgb(31, 20, 8), rgb(15, 15, 19)],     # cave, desert, castle
]


def map_square(colour):
    c = Canvas(colour)
    c.rect(15, 0, 15, 15, 0)
    c.rect(0, 15, 15, 15, 0)
    return c.rows()


def map_walls():
    """15 tiles: for map colours 1-3, a square's quarters with a thick line
    (colour 0) for a closed side: top-right walled right, bottom-left walled
    below, bottom-right walled right, below, and both."""
    out = []
    for colour in (1, 2, 3):
        def square(right, below):
            c = Canvas(colour)
            c.rect(15, 0, 15, 15, 0)
            c.rect(0, 15, 15, 15, 0)
            if right:
                c.rect(13, 0, 15, 15, 0)
            if below:
                c.rect(0, 13, 15, 15, 0)
            return split16(c.rows())
        out += [square(1, 0)[1], square(0, 1)[2], square(1, 0)[3], square(0, 1)[3], square(1, 1)[3]]
    return out


def map_wall_bytes():
    out = bytearray()
    for tile in map_walls():
        out += bytes(encode_tile(tile))
    return out


def biome_tiles(name):
    """16 tiles: 4 kinds of block, 4 corners each."""
    return [tile for fn in BIOME_ART[name] for tile in split16(fn())]


def squish(rows):
    """A 16x16 picture squashed flat and a little wider, sitting on the ground:
    how a critter looks for a moment as it calms down."""
    h, w = 11, 1.18
    out = ['.' * 16] * (16 - h)
    for y in range(h):
        src = rows[min(15, round(y * 16 / h + 0.4))]
        out.append(''.join(src[min(15, max(0, round(7.5 + (x - 7.5) / w)))] for x in range(16)))
    return out


# ---------------------------------------------------------------- underground
# Each biome's room below has a treasure (sprite palette 6, colours 1 body,
# 2 shine, 3 outline); it rides in the critter's spare 16x16 slot.
def golden_carrot():
    rows = [list(r) for r in CARROT]
    for x, y in ((12, 2), (13, 1), (13, 3), (14, 2), (5, 5), (6, 6)):
        if rows[y][x] in '.1':
            rows[y][x] = '2' if rows[y][x] == '.' else '3'
    return [''.join(r) for r in rows]


def pearl_shell():
    c = Canvas(0)
    for y in range(16):
        for x in range(16):
            if (x - 7.5) ** 2 + (y - 11.5) ** 2 <= 50 and y <= 12:
                c.dot(x, y, 1)
    c.rect(6, 12, 9, 13, 1)
    c.outline(3)
    for x0 in (3, 5.5, 10, 12.5):
        for y in range(6, 11):
            x = round(7.5 + (x0 - 7.5) * (y - 3) / 8)
            c.dot(x, y, 3, solid=False)
    c.disc(7.5, 11.2, 1.8, 2)
    return c.rows()


def acorn_hoard():
    c = Canvas(0)
    for cx, cy in ((4.5, 10.5), (11, 10.5), (7.8, 6)):
        c.ellipse(cx, cy + 1, 2.6, 3, 1)
        c.ellipse(cx, cy - 1.5, 3, 1.6, 2)
    c.outline(3)
    for cx, cy in ((4, 9), (11, 9), (8, 4)):
        c.dot(int(cx), int(cy) - 2, 3)
    return c.rows()


def crystal():
    c = Canvas(0)
    for y in range(1, 15):
        w = y if y < 6 else (15 - y) * 0.6
        for x in range(16):
            if abs(x - 7.5) <= w:
                c.dot(x, y, 1)
    c.outline(3)
    for y in range(3, 11):
        c.dot(6, y, 2, solid=False)
    c.dot(5, 4, 2, solid=False)
    return c.rows()


def lily_pearl():
    c = Canvas(0)
    c.ellipse(7.5, 11, 7, 3.6, 1)
    c.outline(3)
    c.dot(7, 13, 3, solid=False)
    c.dot(8, 14, 3, solid=False)
    c.disc(7.5, 8, 2.8, 2)
    for x in range(16):
        for y in range(16):
            if (x - 7.5) ** 2 + (y - 8) ** 2 <= 9.5 and (x - 7.5) ** 2 + (y - 8) ** 2 > 6:
                c.p[y][x] = 3
    c.dot(6, 7, 0, solid=False)
    return c.rows()


def jam_jar():
    c = Canvas(0)
    c.rect(3, 5, 12, 14, 1)
    c.rect(4, 2, 11, 4, 2)
    c.outline(3)
    c.rect(4, 4, 11, 4, 3)
    c.rect(5, 8, 10, 11, 2)
    c.dot(4, 6, 2, solid=False)
    c.dot(4, 7, 2, solid=False)
    return c.rows()


def glow_stone():
    c = Canvas(0)
    c.ellipse(7.5, 9, 5, 4.6, 1)
    c.outline(3)
    c.disc(6, 8, 1.5, 2)
    for x, y in ((1, 3), (14, 4), (2, 14), (13, 13), (8, 1)):
        c.dot(x, y, 2)
    return c.rows()


def old_coin():
    c = Canvas(0)
    c.disc(7.5, 8, 6.5, 1)
    c.outline(3)
    for x in range(16):
        for y in range(16):
            d = (x - 7.5) ** 2 + (y - 8) ** 2
            if 13 <= d <= 22:
                c.p[y][x] = 2
    c.rect(7, 5, 8, 11, 3)
    return c.rows()


def crown():
    return ['................',
            '................',
            '................',
            '.3....33....3...',
            '323..3223..323..',
            '.3...3113...3...',
            '.31.311113.13...',
            '.3113111113113..',
            '.3111112111113..',
            '.3111122211113..',
            '.3111112111113..',
            '.33333333333333.',
            '.3222222222223..',
            '.33333333333333.',
            '................',
            '................']


TREASURE_ART = {'MEADOW': golden_carrot, 'BEACH': pearl_shell, 'FOREST': acorn_hoard,
                'MOUNTAIN': crystal, 'LAKE': lily_pearl, 'VILLAGE': jam_jar, 'CAVE': glow_stone,
                'DESERT': old_coin, 'CASTLE': crown}
TREASURE_PALS = {
    'MEADOW': [0, rgb(31, 26, 4), rgb(8, 24, 6), rgb(12, 6, 1)],       # golden carrot
    'BEACH': [0, rgb(31, 20, 22), rgb(31, 31, 31), rgb(12, 4, 8)],     # pearl shell
    'FOREST': [0, rgb(22, 13, 5), rgb(13, 8, 3), rgb(5, 3, 1)],        # acorn hoard
    'MOUNTAIN': [0, rgb(16, 26, 31), rgb(31, 31, 31), rgb(3, 6, 16)],  # crystal
    'LAKE': [0, rgb(10, 24, 8), rgb(31, 31, 30), rgb(2, 9, 3)],        # lily pad and pearl
    'VILLAGE': [0, rgb(28, 30, 31), rgb(29, 5, 10), rgb(8, 4, 6)],     # jam jar
    'CAVE': [0, rgb(18, 31, 20), rgb(31, 31, 24), rgb(3, 10, 6)],      # glow stone
    'DESERT': [0, rgb(31, 24, 6), rgb(31, 30, 18), rgb(11, 6, 1)],     # old coin
    'CASTLE': [0, rgb(31, 25, 4), rgb(29, 6, 12), rgb(11, 6, 1)],      # crown
}
# The treasure album shows all nine treasures at once as background tiles, but
# only BG palettes 1-4 and 6-7 are free there (0 is text, 5 the HUD). So white
# shine becomes the page colour (0), and alike treasures share a palette.
# Per biome: the BG palette, and what the treasure's colours 1, 2, 3 become.
ALBUM_LOOK = {
    'MEADOW': (1, '123'), 'BEACH': (2, '103'), 'FOREST': (3, '123'),
    'MOUNTAIN': (4, '103'), 'LAKE': (6, '103'), 'VILLAGE': (7, '023'),
    'CAVE': (6, '203'), 'DESERT': (7, '103'), 'CASTLE': (7, '123'),
}
_PAGE = PAL_TEXT[0]
ALBUM_PALS = {
    1: [_PAGE] + TREASURE_PALS['MEADOW'][1:],
    2: [_PAGE] + TREASURE_PALS['BEACH'][1:],
    3: [_PAGE] + TREASURE_PALS['FOREST'][1:],
    4: [_PAGE] + TREASURE_PALS['MOUNTAIN'][1:],
    6: [_PAGE, TREASURE_PALS['LAKE'][1], TREASURE_PALS['CAVE'][1], TREASURE_PALS['LAKE'][3]],
    7: [_PAGE] + TREASURE_PALS['CASTLE'][1:],
}
# What the bunny's white fur turns to once all nine treasures are found.
GOLD_FUR = rgb(31, 26, 8)
# The ears and nose of players 1-3.
EARS = [PAL_BUNNY[2], rgb(12, 19, 31), rgb(12, 25, 9)]


def album_picture(name):
    look = '0' + ALBUM_LOOK[name][1]
    return [''.join(look[int(ch)] for ch in r.replace('.', '0')) for r in TREASURE_ART[name]()]


def mystery():
    """A treasure not found yet: a "?" in a dashed frame."""
    c = Canvas(0)
    for i in range(1, 15):
        if i % 4 != 3:
            for x, y in ((i, 0), (i, 15), (0, i), (15, i)):
                c.dot(x, y, 1)
    for y, row in enumerate(('.2222.', '22..22', '....22', '...22.', '..22..', '..22..', '......', '..22..', '..22..')):
        for x, ch in enumerate(row):
            if ch == '2':
                c.dot(5 + x, 3 + y, 1)
    return c.rows()


# The burrow (sprite palette 7): 1 the dark inside, 2 the dug earth, 3 its edge.
PAL_BURROW = [0, rgb(4, 2, 2), rgb(20, 13, 6), rgb(10, 6, 3)]


def burrow():
    c = Canvas(0)
    c.ellipse(7.5, 10.5, 7.4, 4.6, 2)
    c.outline(3)
    c.ellipse(7.5, 11, 5, 2.6, 1)
    for x, y in ((2, 8), (13, 9), (4, 14), (11, 14)):
        c.dot(x, y, 3, solid=False)
    return c.rows()


def critter_tiles(name):
    """16 tiles: two walking frames, the squished frame, and the treasure of the
    biome's room below, as 8x16 halves (256 bytes per biome)."""
    frames = [CRITTER_ART[name](0), CRITTER_ART[name](1), squish(CRITTER_ART[name](0)),
              TREASURE_ART[name]()]
    return [tile for f in frames for tile in sprite16(f)]


def biome_bytes():
    out = bytearray()
    for name in BIOMES:
        for tile in biome_tiles(name):
            out += bytes(encode_tile(tile))
    return out


def critter_bytes():
    out = bytearray()
    for name in BIOMES:
        for tile in critter_tiles(name):
            out += bytes(encode_tile(tile))
    return out


def tile_bytes():
    t = tile_table()
    out = bytearray(256 * 16)
    for n, rows in t.items():
        out[n * 16:n * 16 + 16] = bytes(encode_tile(rows))
    return out


def preview(path):
    """Draw all tiles and each biome's blocks to a PNG, for checking the art."""
    from PIL import Image
    t = tile_table()
    img = Image.new('RGB', (16 * 9 * 4, 16 * 9 * 4), (40, 40, 40))
    def col(pal, v):
        c = pal[v]
        return ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
    for n, rows in t.items():
        pal = PAL_TEXT
        if BLOCK_TILES <= n < BLOCK_TILES + 16:
            pal = BIOME_PALS[BIOMES[0]][(n - BLOCK_TILES) // 4]
        elif n >= SPR_PUFF:
            pal = [rgb(20, 20, 20)] + PAL_PUFF[1:]
        elif n >= SPR_HEART:
            pal = [rgb(20, 20, 20)] + PAL_ICONS[1:]
        elif n >= SPR_CRITTER:
            pal = [rgb(20, 20, 20)] + CRITTER_PALS[BIOMES[0]][1:]
        elif n >= SPR_CARROT:
            pal = [rgb(20, 20, 20)] + PAL_CARROT[1:]
        elif n >= 192:
            pal = [rgb(17, 28, 10)] + PAL_BUNNY[1:]
        elif n in (38, 39):
            pal = PAL_HUD_CARROT
        elif BG_HEART <= n < BG_STAR:
            pal = PAL_TITLE_HEART
        elif BG_STAR <= n < 48:
            pal = PAL_TITLE_STAR
        ox, oy = (n % 16) * 9, (n // 16) * 9
        for y, r in enumerate(rows):
            for x, ch in enumerate(r.replace('.', '0').replace(' ', '0')):
                img.putpixel((ox + x, oy + y), col(pal, int(ch)))
    img = img.resize((img.width * 3, img.height * 3), Image.NEAREST)
    img.save(path)


if __name__ == '__main__':
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else 'art_preview.png')

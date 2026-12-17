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

# Background palettes 6 and 7: the two mode pictures on the title screen.
PAL_TITLE_HEART = [rgb(31, 31, 29), rgb(31, 6, 8), rgb(31, 20, 22), rgb(8, 3, 4)]
PAL_TITLE_STAR = [rgb(31, 31, 29), rgb(31, 27, 4), rgb(31, 16, 2), rgb(10, 6, 2)]

# Biomes. Each has four kinds of block: 0 ground, 1 decoration (walkable),
# 2 and 3 obstacles. Each kind gets its own palette (BG palettes 1-4).
BIOMES = ['MEADOW', 'BEACH', 'FOREST']

# One critter per biome, with its own sprite palette (1 body, 2 detail, 3 outline).
CRITTER_PALS = {
    'MEADOW': [0, rgb(31, 28, 6), rgb(31, 14, 2), rgb(10, 6, 2)],      # chick
    'BEACH': [0, rgb(31, 10, 6), rgb(31, 31, 31), rgb(10, 2, 2)],      # crab
    'FOREST': [0, rgb(18, 11, 6), rgb(30, 24, 17), rgb(6, 3, 2)],      # hedgehog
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
}
CHARS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.'


def char_tile(ch):
    """Tile number for a character (space is the blank tile)."""
    return 0 if ch == ' ' else 1 + CHARS.index(ch)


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


CRITTER_ART = {'MEADOW': chick, 'BEACH': crab, 'FOREST': hedgehog}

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


BIOME_ART = {
    'MEADOW': [meadow_ground, daisy, round_tree, berry_bush],
    'BEACH': [beach_ground, shell, palm, pool],
    'FOREST': [forest_ground, mushroom, pine, rock],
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
SPR_CRITTER = 204        # + biome * 8 + frame * 4
SPR_HEART = 228
SPR_WARN = 230
SPR_STAR = 232
SPR_ARROW = 234
SPR_PUFF = 236
BG_HEART = 40            # the title's mode pictures (4 background tiles each)
BG_STAR = 44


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
    for b, name in enumerate(BIOMES):
        for kind, fn in enumerate(BIOME_ART[name]):
            for corner, tile in enumerate(split16(fn())):
                t[48 + b * 16 + kind * 4 + corner] = tile
    pics = [(SPR_BUNNY_A, BUNNY_A), (SPR_BUNNY_B, BUNNY_B), (SPR_CARROT, CARROT), (SPR_PUFF, puff())]
    for b, name in enumerate(BIOMES):
        for step in (0, 1):
            pics.append((SPR_CRITTER + b * 8 + step * 4, CRITTER_ART[name](step)))
    for base, pic in pics:
        for i, tile in enumerate(sprite16(pic)):
            t[base + i] = tile
    for base, pic in ((SPR_HEART, ICON_HEART), (SPR_WARN, ICON_WARN), (SPR_STAR, ICON_STAR),
                      (SPR_ARROW, ICON_ARROW)):
        pic = [r.ljust(8, '.') for r in pic]
        t[base], t[base + 1] = pic[:8], pic[8:]
    for base, pic in ((BG_HEART, big_heart()), (BG_STAR, big_star())):
        for i, tile in enumerate(split16(pic)):
            t[base + i] = tile
    return t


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
        if 48 <= n < 192:
            b, k = (n - 48) // 16, (n - 48) % 16 // 4
            pal = BIOME_PALS[BIOMES[b]][k]
        elif n >= SPR_PUFF:
            pal = [rgb(20, 20, 20)] + PAL_PUFF[1:]
        elif n >= SPR_HEART:
            pal = [rgb(20, 20, 20)] + PAL_ICONS[1:]
        elif n >= SPR_CRITTER:
            b = (n - SPR_CRITTER) // 8
            pal = [rgb(20, 20, 20)] + CRITTER_PALS[BIOMES[b]][1:]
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

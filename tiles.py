"""
tiles.py — Tile pixel art (8x8) and VRAM index constants for Bunny Quest.
9 visually distinct zones share one 256-tile bank.
"""

# ── encoding helper ────────────────────────────────────────────
def enc(pix):
    """8x8 pixel array (values 0-3) → 16-byte 2bpp tile."""
    out = []
    for row in pix:
        p0 = p1 = 0
        for b, c in enumerate(row):
            if c & 1: p0 |= 0x80 >> b
            if c & 2: p1 |= 0x80 >> b
        out += [p0, p1]
    return out

# ── tile index constants ────────────────────────────────────────
# OBJ tiles 0x00-0x09 (8x16 mode: each sprite uses tile N + tile N+1)
TL_BUNNY_T_F1  = 0x00   # bunny head F1, body at 0x01
TL_BUNNY_B_F1  = 0x01
TL_BUNNY_T_F2  = 0x02   # bunny head F2 (same head art), body F2 walks
TL_BUNNY_B_F2  = 0x03
TL_CARROT      = 0x04   # carrot art at 0x04, blank bottom at 0x05
TL_BLANK_OBJ   = 0x05
TL_STAR        = 0x06   # star art at 0x06, blank bottom at 0x07
TL_FLOWER_OBJ  = 0x08   # flower art at 0x08, blank bottom at 0x09
TL_MOB         = 0x0A   # IP-1125: combat sub-mode mob, blank bottom at 0x0B
TL_MOB_BOT     = 0x0B
TL_PROJECTILE     = 0x0C   # IP-1125: combat sub-mode projectile, blank bottom at 0x0D
TL_PROJECTILE_BOT = 0x0D

# Big Treasure OBJ (Infinite Mode) — ROM is within ~100 free bytes of the
# 32KB budget (see build_rom.py's own printed total), so this reuses the
# ordinary top+bottom OBJ tile pair (the same shape TL_CARROT/TL_STAR/
# TL_FLOWER_OBJ already use) rather than four separate quadrant tiles —
# fits the two already-unused slots at the tail of the Castle zone-tile
# block (0xB6-0xB7, both < TILE_DATA_TILES's existing 184 cap) instead of
# growing TILE_DATA_TILES at all. See tiles.py's own treasure_big_top/bot
# comment for how one X-flipped appended OAM entry doubles this into a
# full 16x16 image.
TL_TREASURE_BIG      = 0xB6   # top half
TL_TREASURE_BIG_BOT  = 0xB7   # bottom half (real art, not blank -- unlike
                               # the other OBJ pairs above)

# UI tiles 0x10-0x1F
TL_BG_BLANK     = 0x10
TL_HEART_FULL   = 0x11
TL_HEART_EMPTY  = 0x12
TL_CARROT_ICON  = 0x13   # mini carrot in score bar
TL_STAR_ICON_BG = 0x14
TL_BORDER_H     = 0x15
TL_ARROW_R      = 0x16
TL_ARROW_L      = 0x17
TL_ARROW_U      = 0x18
TL_ARROW_D      = 0x19
TL_BLOCKED_U    = 0x1A   # IP-1081 (FS-108/FR-2330): maze-blocked edge indicator,
TL_BLOCKED_D    = 0x1B   # a broken/dashed bar (silhouette-distinct from the solid
TL_BLOCKED_L    = 0x1C   # arrowhead), one per direction per GDS-08 section 10.
TL_BLOCKED_R    = 0x1D   # 0x1E-0x1F remain free.

# Digits 0x20-0x29
TL_DIGIT_0      = 0x20

# Font A-Z 0x40-0x59, punctuation 0x5A-0x61
TL_FONT_A       = 0x40
TL_FONT_SP      = 0x5A
TL_FONT_DOT     = 0x5B
TL_FONT_BANG    = 0x5C
TL_FONT_QM      = 0x5D
TL_FONT_COMMA   = 0x5E
TL_FONT_APOS    = 0x5F
TL_FONT_DASH    = 0x60
TL_FONT_COLON   = 0x61

# Zone tiles 0x70-0xCF (80 slots)
# ── Zone 0: Beach ─────────────────
TL_SAND          = 0x70
TL_SAND_RIPPLE   = 0x71
TL_WATER_TOP     = 0x72   # foamy edge
TL_WATER_MID     = 0x73   # plain water
TL_PALM_TOP      = 0x74
TL_PALM_BOT      = 0x75
TL_SHELL         = 0x76
# ── Zone 1: Forest ─────────────────
TL_GRASS         = 0x78
TL_GRASS_TUFT    = 0x79
TL_TREE_TOP      = 0x7A
TL_TREE_BOT      = 0x7B
TL_MUSHROOM      = 0x7C
TL_LOG           = 0x7D
# ── Zone 2: Mountain ───────────────
TL_SNOW          = 0x80
TL_SNOW_BUMP     = 0x81
TL_PEAK_TOP      = 0x82
TL_PEAK_BOT      = 0x83
TL_ROCK_BIG      = 0x84
TL_ICICLE        = 0x85
# ── Zone 3: Lake ───────────────────
TL_WATER_DEEP    = 0x88
TL_WATER_RIPPLE  = 0x89
TL_LILYPAD       = 0x8A
TL_REED          = 0x8B
TL_FISH          = 0x8C
TL_PIER          = 0x8D
# ── Zone 4: Village ────────────────
TL_COBBLE        = 0x90
TL_COBBLE_VAR    = 0x91
TL_HOUSE_TOP     = 0x92
TL_HOUSE_BOT     = 0x93
TL_LANTERN       = 0x94
TL_FENCE         = 0x95
# ── Zone 5: Cave ───────────────────
TL_CAVE_FLOOR    = 0x98
TL_CAVE_BUMP     = 0x99
TL_CAVE_WALL     = 0x9A
TL_CRYSTAL       = 0x9B
TL_DRIP          = 0x9C
TL_BAT           = 0x9D
# ── Zone 6: Desert ─────────────────
TL_DUNE          = 0xA0
TL_DUNE_BUMP     = 0xA1
TL_CACTUS_TOP    = 0xA2
TL_CACTUS_BOT    = 0xA3
TL_BONES         = 0xA4
TL_PYRAMID       = 0xA5
# ── Zone 7: Plains ─────────────────
TL_PLAIN_GRASS   = 0xA8
TL_FLOWER_RED    = 0xA9
TL_FLOWER_BLUE   = 0xAA
TL_FLOWER_YEL    = 0xAB
TL_BUTTERFLY     = 0xAC
TL_TALL_GRASS    = 0xAD
# ── Zone 8: Castle ─────────────────
TL_CASTLE_BRICK  = 0xB0
TL_CASTLE_GOLD   = 0xB1
TL_BANNER_TOP    = 0xB2
TL_BANNER_BOT    = 0xB3
TL_GATE          = 0xB4
TL_TORCH         = 0xB5

def char_to_tile(c):
    if 'A' <= c <= 'Z': return TL_FONT_A + (ord(c) - ord('A'))
    if '0' <= c <= '9': return TL_DIGIT_0 + (ord(c) - ord('0'))
    return {' ':TL_FONT_SP, '.':TL_FONT_DOT, '!':TL_FONT_BANG,
            '?':TL_FONT_QM, ',':TL_FONT_COMMA, "'":TL_FONT_APOS,
            '-':TL_FONT_DASH, ':':TL_FONT_COLON}.get(c, TL_FONT_SP)

# ── pixel art ──────────────────────────────────────────────────
# Bunny — OBJ pal 0: 0=transparent 1=white 2=light-pink 3=hot-pink
def bunny_top_f1(): return enc([
    [0,3,3,0,0,3,3,0],   # tall ears
    [0,3,2,3,3,2,3,0],
    [3,3,2,3,3,2,3,3],
    [3,1,3,3,3,3,1,3],   # head top
    [3,1,1,1,1,1,1,3],
    [3,1,3,1,1,3,1,3],   # eyes
    [3,2,1,2,2,1,2,3],   # cheeks + nose
    [0,3,1,1,1,1,3,0],
])
def bunny_bot_f1(): return enc([
    [0,3,1,1,1,1,3,0],   # neck
    [3,1,1,2,2,1,1,3],
    [3,1,2,2,2,2,1,3],   # belly
    [3,1,2,2,2,2,1,3],
    [3,1,1,2,2,1,1,3],
    [0,3,1,1,1,1,3,0],
    [0,3,3,0,0,3,3,0],   # both legs grounded
    [3,3,1,0,0,1,3,3],
])
def bunny_bot_f2(): return enc([
    [0,3,1,1,1,1,3,0],
    [3,1,1,2,2,1,1,3],
    [3,1,2,2,2,2,1,3],
    [3,1,2,2,2,2,1,3],
    [3,1,1,2,2,1,1,3],
    [0,3,1,1,1,1,3,0],
    [3,3,3,0,0,3,3,3],   # legs splayed (walking)
    [3,1,0,0,0,0,1,3],
])

# Carrot OBJ — pal 3: black/lite-orange/orange/dark-green
# 1=light orange, 2=orange (carrot body), 3=green (leaves)
def carrot_obj(): return enc([
    [0,0,0,3,3,0,0,0],
    [0,0,3,3,3,3,0,0],
    [0,3,3,2,3,3,3,0],
    [0,0,1,2,2,1,0,0],
    [0,0,1,2,2,1,0,0],
    [0,0,0,2,2,0,0,0],
    [0,0,0,1,2,0,0,0],
    [0,0,0,0,1,0,0,0],
])

# Big Treasure OBJ (Infinite Mode only) — a hand-authored 16x16 cut-gem
# icon (2x the linear size, 4x the area of the other 8x8 collectible art),
# following the kite/rhombus-cut silhouette used across GB-era collect-a-
# thons for a "valuable gem" pickup (R211's own comparative case-study
# convention; closest well-known reference point is the Zelda: Link's
# Awakening rupee icon). Silhouette-first per R209 (docs/research/
# encyclopedia/R209-pixel-art-technique.md): the left half is drawn by
# hand below as an explicit reach-per-row table (not a distance formula),
# widest across the vertical middle, tapering to a point top and bottom;
# the RIGHT half is the SAME art X-flip-mirrored at runtime (see
# update_oam's own uo_t2/append-block comments) rather than a second
# drawn half, so the shape is symmetric by construction. Per-row shading
# is deliberately asymmetric top/bottom (R209's outline+base+highlight
# budgeting): the top tile gets a highlight facet near its outer edge
# (as if lit from above), the bottom tile is outline+body only (in
# shadow) -- the standard "faceted gem" light/dark split. Uses OBJ
# palette 1 (LITE_YEL/GOLD/PURPLE, already defined for the star pickup)
# instead of the carrot's own orange/green palette 3 -- gold+purple reads
# as "treasure" far more directly than carrot colors, and update_oam's
# own uo_t2/append code writes this palette explicitly rather than
# through the generic type+1 palette convention the other collectibles
# share. 1=highlight (pale gold), 2=body (rich gold), 3=outline/shadow
# (deep purple).
# reach[row] = how many columns (counting inward from this tile's own
# right edge, the shared mirror line) are filled at that row.
_TREASURE_BIG_REACH = [0, 1, 3, 5, 6, 7, 8, 8,   # top tile, rows 0-7
                        8, 8, 7, 6, 5, 3, 1, 0]  # bottom tile, rows 8-15 (mirrors top)

def _treasure_big_row(reach, top):
    row = [0] * 8
    if reach == 0:
        return row
    cols = range(8 - reach, 8)
    edge = 8 - reach          # outermost filled column -- outline/shadow
    row[edge] = 3
    for c in cols:
        if c == edge:
            continue
        # Top tile: a highlight band just inside the edge (lit facet).
        # Bottom tile: no highlight -- body only (in shadow).
        if top and c in (edge + 1, edge + 2) and reach >= 3:
            row[c] = 1
        else:
            row[c] = 2
    return row

def treasure_big_top():
    return enc([_treasure_big_row(_TREASURE_BIG_REACH[r], True) for r in range(8)])

def treasure_big_bot():
    return enc([_treasure_big_row(_TREASURE_BIG_REACH[r + 8], False) for r in range(8)])

def star_obj(): return enc([
    [0,0,0,2,2,0,0,0],
    [0,0,2,3,3,2,0,0],
    [0,2,3,2,2,3,2,0],
    [2,3,3,3,3,3,3,2],
    [2,3,3,3,3,3,3,2],
    [0,2,3,2,2,3,2,0],
    [0,0,2,3,3,2,0,0],
    [0,0,0,2,2,0,0,0],
])

def flower_obj(): return enc([
    [0,0,1,2,2,1,0,0],
    [0,1,2,3,3,2,1,0],
    [1,2,3,1,1,3,2,1],
    [2,3,1,2,2,1,3,2],
    [2,3,1,2,2,1,3,2],
    [1,2,3,1,1,3,2,1],
    [0,1,2,3,3,2,1,0],
    [0,0,1,2,2,1,0,0],
])

# Mob OBJ (IP-1125, combat sub-mode) -- pal 4 repurposed from the shipped
# "unused / cursor" placeholder: 1=light body, 2=body, 3=dark outline/spikes.
# Simple, non-graphic silhouette per R218's own "poof" convention -- no
# blood/gore, reads as a blob-with-spikes creature, distinct from every
# existing OBJ tile (bunny/carrot/star/flower).
def mob_obj(): return enc([
    [0,3,0,0,0,0,3,0],
    [3,2,3,0,0,3,2,3],
    [3,2,2,3,3,2,2,3],
    [2,2,1,2,2,1,2,2],
    [2,2,3,2,2,3,2,2],
    [2,2,2,2,2,2,2,2],
    [3,2,2,2,2,2,2,3],
    [0,3,3,3,3,3,3,0],
])

# Projectile OBJ (IP-1125) -- pal 5 repurposed from the shipped white
# placeholder: 1=light core, 2=mid, 3=outer glow. A small radiating orb,
# distinct from every existing OBJ tile and from mob_obj() above.
def projectile_obj(): return enc([
    [0,0,0,3,3,0,0,0],
    [0,0,3,2,2,3,0,0],
    [0,3,2,1,1,2,3,0],
    [3,2,1,1,1,1,2,3],
    [3,2,1,1,1,1,2,3],
    [0,3,2,1,1,2,3,0],
    [0,0,3,2,2,3,0,0],
    [0,0,0,3,3,0,0,0],
])

# ── Beach (palette 1=sand) ──────────────
def sand_plain(): return enc([
    [1,1,1,2,1,1,1,1],
    [1,2,1,1,1,1,2,1],
    [1,1,1,1,2,1,1,1],
    [2,1,1,1,1,1,1,2],
    [1,1,1,2,1,1,1,1],
    [1,1,2,1,1,2,1,1],
    [1,1,1,1,1,1,1,2],
    [1,2,1,1,2,1,1,1],
])
def sand_ripple(): return enc([
    [1,1,2,2,1,1,2,1],
    [2,2,1,1,2,2,1,1],
    [1,1,1,2,1,1,1,2],
    [1,1,1,1,2,1,2,1],
    [2,1,1,2,1,1,1,1],
    [1,2,1,1,1,2,2,1],
    [1,1,2,2,1,1,1,2],
    [1,1,1,1,1,2,1,1],
])
# Water (palette 3=blue: light/mid/dark/navy)
def water_top(): return enc([
    [1,2,2,1,2,2,1,2],
    [2,1,1,2,1,1,2,1],
    [2,2,3,3,3,3,2,2],
    [3,3,2,2,2,2,3,3],
    [2,3,3,3,3,3,3,2],
    [3,3,3,3,3,3,3,3],
    [3,2,3,3,3,3,2,3],
    [3,3,3,2,2,3,3,3],
])
def water_mid(): return enc([
    [3,3,3,3,3,3,3,3],
    [3,2,3,3,3,3,2,3],
    [3,3,3,2,2,3,3,3],
    [3,3,3,3,3,3,3,3],
    [2,3,3,3,3,3,3,2],
    [3,3,2,3,3,2,3,3],
    [3,3,3,3,3,3,3,3],
    [3,2,3,3,3,3,2,3],
])
def palm_top(): return enc([   # palette 6 (tree green)
    [0,0,0,3,0,0,0,0],
    [0,3,2,2,2,3,0,0],
    [3,2,1,3,3,1,2,3],
    [3,1,3,3,3,3,1,3],
    [0,2,3,3,3,3,2,0],
    [3,1,3,3,3,3,1,3],
    [0,3,2,2,2,3,0,0],
    [0,0,0,3,0,0,0,0],
])
def palm_bot(): return enc([   # palette 1 (sand-brown)
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,2,0,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,2,3,0,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,2,0,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,3,0,0,0],
])
def shell(): return enc([   # palette 5 (pink)
    [0,0,1,2,2,1,0,0],
    [0,1,2,3,3,2,1,0],
    [1,2,3,2,2,3,2,1],
    [1,2,3,1,1,3,2,1],
    [1,2,3,2,2,3,2,1],
    [0,1,2,3,3,2,1,0],
    [0,0,1,2,2,1,0,0],
    [0,0,0,1,1,0,0,0],
])

# ── Forest (palette 0=grass green) ──────
def grass_tile(): return enc([
    [1,1,2,1,1,1,1,2],
    [1,2,1,1,2,1,1,1],
    [1,1,1,1,1,1,2,1],
    [2,1,1,2,1,1,1,1],
    [1,1,1,1,1,1,1,2],
    [1,2,1,1,1,2,1,1],
    [1,1,1,2,1,1,1,1],
    [1,1,2,1,1,1,2,1],
])
def grass_tuft(): return enc([
    [1,1,2,3,2,1,1,1],
    [1,2,3,2,3,2,1,1],
    [1,1,2,1,1,1,2,1],
    [1,1,1,1,1,2,1,1],
    [1,2,1,3,1,1,1,2],
    [1,2,3,2,3,2,1,1],
    [1,1,2,1,1,2,3,1],
    [1,1,1,1,1,1,2,1],
])
def tree_top(): return enc([   # palette 6 (tree)
    [0,0,1,2,2,1,0,0],
    [0,1,2,3,3,2,1,0],
    [1,2,3,2,2,3,2,1],
    [2,3,3,3,3,3,3,2],
    [2,3,2,3,3,2,3,2],
    [1,2,3,3,3,3,2,1],
    [0,1,2,3,3,2,1,0],
    [0,0,1,2,2,1,0,0],
])
def tree_bot(): return enc([   # palette 6
    [0,0,0,3,3,0,0,0],
    [0,0,3,2,3,3,0,0],
    [0,0,3,2,2,3,0,0],
    [0,0,3,2,3,3,0,0],
    [0,0,3,3,2,3,0,0],
    [0,0,3,2,3,3,0,0],
    [0,1,1,1,1,1,1,0],
    [1,1,1,1,1,1,1,1],
])
def mushroom(): return enc([   # palette 7 (pink/purple)
    [0,0,3,3,3,0,0,0],
    [0,3,2,1,2,3,0,0],
    [3,2,1,1,1,2,3,0],
    [3,2,1,1,1,1,3,0],
    [3,2,2,2,2,2,3,0],
    [0,0,1,1,1,0,0,0],
    [0,0,1,1,1,0,0,0],
    [0,0,3,3,3,0,0,0],
])
def log_tile(): return enc([   # palette 1 (brown)
    [0,1,1,1,1,1,1,0],
    [1,2,2,3,3,2,2,1],
    [3,2,3,2,2,3,2,3],
    [3,2,2,3,3,2,2,3],
    [3,2,3,2,2,3,2,3],
    [3,2,2,3,3,2,2,3],
    [1,2,2,3,3,2,2,1],
    [0,1,1,1,1,1,1,0],
])

# ── Mountain (palette 4=stone+snow) ─────
def snow_plain(): return enc([
    [1,1,1,1,2,1,1,1],
    [1,1,2,1,1,1,1,1],
    [1,1,1,1,1,2,1,1],
    [2,1,1,1,1,1,1,2],
    [1,1,1,2,1,1,1,1],
    [1,2,1,1,1,1,2,1],
    [1,1,1,1,1,1,1,1],
    [1,1,1,2,1,1,1,1],
])
def snow_bump(): return enc([
    [0,0,1,1,1,1,0,0],
    [0,1,2,1,1,2,1,0],
    [1,1,1,1,1,1,1,1],
    [1,2,1,1,1,1,2,1],
    [1,1,2,1,1,2,1,1],
    [1,2,1,1,1,1,2,1],
    [1,1,1,2,2,1,1,1],
    [1,1,1,1,1,1,1,1],
])
def peak_top(): return enc([   # palette 4 (stone gray)
    [0,0,0,1,1,0,0,0],
    [0,0,1,2,1,1,0,0],
    [0,0,1,1,2,1,0,0],
    [0,1,2,2,1,2,1,0],
    [0,1,1,3,2,1,1,0],
    [1,2,2,3,3,2,2,1],
    [1,3,2,3,3,3,2,1],
    [2,3,3,3,3,3,3,2],
])
def peak_bot(): return enc([   # palette 4
    [3,2,3,3,3,3,2,3],
    [3,3,3,2,2,3,3,3],
    [2,3,3,3,3,3,3,2],
    [3,3,3,3,3,3,3,3],
    [3,3,2,3,3,2,3,3],
    [3,3,3,3,3,3,3,3],
    [2,3,3,3,3,3,3,2],
    [3,3,3,3,3,3,3,3],
])
def rock_big(): return enc([   # palette 4
    [0,0,2,2,2,2,0,0],
    [0,2,1,1,1,2,3,0],
    [2,1,1,1,2,1,2,3],
    [2,1,2,1,1,1,2,3],
    [2,1,1,1,1,2,2,3],
    [2,1,1,2,1,1,2,3],
    [0,2,2,1,1,2,3,0],
    [0,0,2,3,3,3,0,0],
])
def icicle(): return enc([   # palette 3 (water blue) -- icy
    [1,2,1,1,1,2,1,2],
    [0,3,3,1,1,3,3,1],
    [0,2,3,3,3,2,2,0],
    [0,0,3,2,2,3,0,0],
    [0,0,2,3,3,2,0,0],
    [0,0,0,2,2,0,0,0],
    [0,0,0,3,2,0,0,0],
    [0,0,0,0,2,0,0,0],
])

# ── Lake (palette 3=water) ──────────────
def water_deep(): return enc([
    [3,3,3,3,3,3,3,3],
    [3,3,3,2,2,3,3,3],
    [3,3,3,3,3,3,3,3],
    [3,2,3,3,3,3,2,3],
    [3,3,3,2,3,3,3,3],
    [3,3,3,3,3,3,3,3],
    [3,3,2,3,3,2,3,3],
    [3,3,3,3,3,3,3,3],
])
def water_ripple(): return enc([
    [3,3,1,1,3,3,1,3],
    [1,1,3,3,1,1,3,3],
    [3,3,3,1,3,3,3,1],
    [3,3,3,3,1,3,1,3],
    [1,3,3,1,3,3,3,3],
    [3,1,3,3,3,1,1,3],
    [3,3,1,1,3,3,3,1],
    [3,3,3,3,3,1,3,3],
])
def lilypad(): return enc([   # palette 6 (lily green)
    [0,0,1,2,2,1,0,0],
    [0,1,3,2,2,3,1,0],
    [1,3,2,2,2,2,3,1],
    [3,2,2,2,2,2,2,3],
    [3,2,2,1,1,2,2,3],
    [1,3,2,2,2,2,3,1],
    [0,1,3,3,3,3,1,0],
    [0,0,1,1,1,1,0,0],
])
def reed(): return enc([   # palette 6
    [0,0,3,0,0,3,0,0],
    [0,2,3,0,2,3,0,0],
    [0,2,3,2,2,3,0,0],
    [0,3,3,3,3,3,0,3],
    [0,2,3,3,2,3,0,3],
    [0,2,3,3,2,3,2,3],
    [0,2,3,3,2,3,2,3],
    [3,2,3,3,2,3,2,3],
])
def fish(): return enc([   # palette 7 (orange/pink)
    [0,0,0,0,0,0,0,0],
    [0,0,2,2,2,1,0,0],
    [0,2,3,2,2,2,1,0],
    [3,2,1,2,2,2,3,1],
    [3,2,2,2,2,2,3,1],
    [0,2,3,2,2,2,1,0],
    [0,0,2,2,2,1,0,0],
    [0,0,0,0,0,0,0,0],
])
def pier(): return enc([   # palette 1 (brown)
    [3,3,3,3,3,3,3,3],
    [2,2,2,2,2,2,2,2],
    [3,3,3,3,3,3,3,3],
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,3,3,0,0,0],
])

# ── Village (palette 5=brick + accents) ─
def cobble(): return enc([   # palette 4 (gray cobble)
    [3,2,2,3,3,2,2,3],
    [2,1,1,2,2,1,1,2],
    [2,1,2,2,2,2,1,2],
    [3,2,2,3,3,2,2,3],
    [2,2,3,2,2,3,2,2],
    [1,1,2,1,1,2,1,1],
    [1,2,2,1,1,2,2,1],
    [2,3,3,2,2,3,3,2],
])
def cobble_var(): return enc([   # palette 4
    [2,2,3,3,2,2,3,3],
    [1,1,2,2,1,1,2,2],
    [1,2,2,1,1,2,2,1],
    [2,3,3,2,2,3,3,2],
    [3,3,2,2,3,3,2,2],
    [2,2,1,1,2,2,1,1],
    [2,1,1,2,2,1,1,2],
    [3,2,2,3,3,2,2,3],
])
def house_top(): return enc([   # palette 5 (brick red)
    [0,0,0,3,3,0,0,0],
    [0,0,3,2,2,3,0,0],
    [0,3,2,1,1,2,3,0],
    [3,2,1,2,2,1,2,3],
    [3,1,2,3,3,2,1,3],
    [3,2,1,1,1,1,2,3],
    [3,3,3,3,3,3,3,3],
    [2,1,2,1,2,1,2,1],
])
def house_bot(): return enc([   # palette 5
    [3,2,3,2,3,2,3,2],
    [2,3,2,3,2,3,2,3],
    [3,2,2,1,1,2,2,3],
    [2,1,1,3,3,1,1,2],
    [3,1,1,3,3,1,1,3],
    [2,1,1,3,3,1,1,2],
    [3,2,2,1,1,2,2,3],
    [3,3,3,3,3,3,3,3],
])
def lantern(): return enc([   # palette 2 (gold UI)
    [0,0,0,3,3,0,0,0],
    [0,0,3,2,2,3,0,0],
    [0,3,3,3,3,3,3,0],
    [0,3,2,3,3,2,3,0],
    [0,3,3,2,2,3,3,0],
    [0,3,2,3,3,2,3,0],
    [0,0,3,2,2,3,0,0],
    [0,0,0,3,3,0,0,0],
])
def fence(): return enc([   # palette 1 (wood)
    [3,3,1,3,3,1,3,3],
    [2,2,1,2,2,1,2,2],
    [3,3,3,3,3,3,3,3],
    [2,2,2,2,2,2,2,2],
    [3,3,1,3,3,1,3,3],
    [2,2,1,2,2,1,2,2],
    [3,3,1,3,3,1,3,3],
    [2,2,1,2,2,1,2,2],
])

# ── Cave (palette 4=dark stone, 7=crystal) ─
def cave_floor(): return enc([   # palette 4
    [3,3,3,3,3,3,3,3],
    [3,2,3,3,3,2,3,3],
    [3,3,3,2,3,3,3,3],
    [3,3,2,3,3,3,3,2],
    [2,3,3,3,3,3,2,3],
    [3,3,3,3,2,3,3,3],
    [3,2,3,3,3,3,3,3],
    [3,3,3,3,3,2,3,3],
])
def cave_bump(): return enc([   # palette 4
    [3,3,3,3,3,3,3,3],
    [3,3,2,2,2,2,3,3],
    [3,2,1,1,1,1,2,3],
    [3,2,1,2,2,1,2,3],
    [3,2,1,1,1,1,2,3],
    [3,3,2,2,2,2,3,3],
    [3,3,3,3,3,3,3,3],
    [3,3,3,3,3,3,3,3],
])
def cave_wall(): return enc([   # palette 4
    [2,2,1,1,1,2,2,2],
    [2,3,3,2,2,3,3,2],
    [3,3,2,3,3,2,3,3],
    [3,2,3,3,3,3,2,3],
    [3,2,3,3,3,3,2,3],
    [3,3,2,3,3,2,3,3],
    [2,3,3,2,2,3,3,2],
    [2,2,1,1,1,2,2,2],
])
def crystal(): return enc([   # palette 7 (purple)
    [0,0,1,2,2,1,0,0],
    [0,1,2,3,3,2,1,0],
    [1,2,3,2,2,3,2,1],
    [2,3,2,1,1,2,3,2],
    [2,3,2,1,1,2,3,2],
    [1,2,3,2,2,3,2,1],
    [0,1,2,3,3,2,1,0],
    [0,0,1,2,2,1,0,0],
])
def drip(): return enc([   # palette 3 (water)
    [0,0,0,2,2,0,0,0],
    [0,0,2,3,3,2,0,0],
    [0,0,2,3,3,2,0,0],
    [0,0,0,2,2,0,0,0],
    [0,0,0,0,0,0,0,0],
    [0,0,0,1,1,0,0,0],
    [0,0,1,3,3,1,0,0],
    [0,0,0,1,1,0,0,0],
])
def bat(): return enc([   # palette 4 (dark)
    [0,0,0,0,0,0,0,0],
    [3,3,0,0,0,0,3,3],
    [3,2,3,3,3,3,2,3],
    [2,3,1,3,3,1,3,2],
    [2,3,3,3,3,3,3,2],
    [0,2,3,3,3,3,2,0],
    [0,0,2,3,3,2,0,0],
    [0,0,0,0,0,0,0,0],
])

# ── Desert (palette 1=sand, recolored) ───
def dune(): return enc([   # palette 1 — orange-tinted sand via palette
    [1,2,1,1,1,1,2,1],
    [2,1,1,2,2,1,1,2],
    [1,1,2,1,1,2,1,1],
    [1,2,1,1,1,1,2,1],
    [2,1,1,1,2,1,1,1],
    [1,1,2,1,1,1,1,2],
    [1,2,1,2,1,1,2,1],
    [1,1,1,1,2,1,1,1],
])
def dune_bump(): return enc([   # palette 1
    [0,0,1,1,2,2,1,0],
    [0,1,2,2,1,1,2,1],
    [1,2,1,1,2,2,1,2],
    [2,1,2,2,1,1,2,1],
    [1,2,1,1,2,2,1,1],
    [2,1,2,2,1,1,1,2],
    [1,2,1,1,2,2,2,1],
    [2,1,2,1,1,1,1,2],
])
def cactus_top(): return enc([   # palette 6 (cactus green)
    [0,0,3,3,0,0,0,0],
    [0,3,2,2,3,0,0,3],
    [0,3,2,1,3,3,3,2],
    [0,3,2,1,2,2,3,2],
    [0,3,2,1,1,1,3,2],
    [0,3,2,1,1,1,3,2],
    [0,3,2,1,1,1,3,3],
    [0,3,2,1,1,1,3,0],
])
def cactus_bot(): return enc([   # palette 6
    [0,3,2,1,1,1,3,0],
    [0,3,2,1,1,1,3,0],
    [0,3,2,1,1,1,3,0],
    [0,3,2,1,1,1,3,0],
    [3,3,2,1,1,1,3,0],
    [3,3,3,3,3,3,3,0],
    [0,3,3,3,3,3,0,0],
    [0,0,0,0,0,0,0,0],
])
def bones(): return enc([   # palette 4 (white-ish gray)
    [0,1,1,0,0,1,1,0],
    [1,2,2,1,1,2,2,1],
    [1,1,1,1,1,1,1,1],
    [0,0,1,2,2,1,0,0],
    [0,0,1,2,2,1,0,0],
    [1,1,1,2,2,1,1,1],
    [1,2,2,1,1,2,2,1],
    [0,1,1,0,0,1,1,0],
])
def pyramid(): return enc([   # palette 1 (sand)
    [0,0,0,3,3,0,0,0],
    [0,0,2,3,3,2,0,0],
    [0,0,2,2,2,3,0,0],
    [0,2,2,2,3,2,3,0],
    [0,2,1,2,2,2,3,0],
    [2,2,1,2,1,2,2,3],
    [2,1,2,1,2,1,2,3],
    [3,3,3,3,3,3,3,3],
])

# ── Plains (palette 0=grass green) ───────
def plain_grass(): return enc([
    [1,2,1,1,1,1,2,1],
    [1,1,1,2,1,1,1,2],
    [2,1,1,1,1,2,1,1],
    [1,1,2,1,1,1,1,1],
    [1,2,1,1,2,1,1,2],
    [1,1,1,2,1,1,2,1],
    [2,1,1,1,1,2,1,1],
    [1,1,2,1,1,1,1,2],
])
def flower_red(): return enc([   # palette 5 (red/pink)
    [0,0,2,3,3,2,0,0],
    [0,2,3,1,1,3,2,0],
    [2,3,1,2,2,1,3,2],
    [2,3,2,3,3,2,3,2],
    [2,3,1,2,2,1,3,2],
    [0,2,3,1,1,3,2,0],
    [0,0,3,3,3,3,0,0],
    [0,0,0,3,3,0,0,0],
])
def flower_blue(): return enc([   # palette 3 (blue)
    [0,0,1,2,2,1,0,0],
    [0,1,2,3,3,2,1,0],
    [1,2,3,1,1,3,2,1],
    [2,3,1,2,2,1,3,2],
    [1,2,3,1,1,3,2,1],
    [0,1,2,3,3,2,1,0],
    [0,0,1,2,2,1,0,0],
    [0,0,0,2,2,0,0,0],
])
def flower_yel(): return enc([   # palette 2 (gold/yellow UI)
    [0,0,2,3,3,2,0,0],
    [0,2,3,1,1,3,2,0],
    [2,3,1,2,2,1,3,2],
    [2,3,2,3,3,2,3,2],
    [2,3,1,2,2,1,3,2],
    [0,2,3,1,1,3,2,0],
    [0,0,2,3,3,2,0,0],
    [0,0,0,2,2,0,0,0],
])
def butterfly(): return enc([   # palette 7 (purple)
    [0,3,3,0,3,3,3,0],
    [3,2,2,3,3,1,2,3],
    [3,1,2,2,2,2,1,3],
    [3,3,2,3,3,2,3,3],
    [3,2,3,2,2,3,2,3],
    [3,1,2,2,2,2,1,3],
    [3,2,1,3,3,1,2,3],
    [0,3,3,0,3,3,3,0],
])
def tall_grass(): return enc([   # palette 0
    [0,3,0,3,0,3,0,3],
    [3,2,3,2,3,2,3,2],
    [3,2,3,2,3,2,3,2],
    [3,2,3,2,3,2,3,2],
    [2,3,2,3,2,3,2,3],
    [2,3,2,3,2,3,2,3],
    [1,2,1,2,1,2,1,2],
    [2,2,2,2,2,2,2,2],
])

# ── Castle (palette 5=brick red, 2=gold) ─
def castle_brick(): return enc([   # palette 5 (red)
    [3,2,2,2,3,3,2,2],
    [2,1,1,1,2,2,1,1],
    [2,1,2,1,2,2,1,2],
    [3,2,2,2,3,3,2,2],
    [2,2,3,3,2,2,2,3],
    [1,1,2,2,1,1,1,2],
    [1,2,1,2,1,2,1,1],
    [2,2,3,3,2,2,2,3],
])
def castle_gold(): return enc([   # palette 2 (UI gold)
    [3,2,2,3,3,2,2,3],
    [2,1,1,2,2,1,1,2],
    [3,2,3,3,3,3,2,3],
    [2,3,3,1,1,3,3,2],
    [2,3,1,3,3,1,3,2],
    [3,2,3,3,3,3,2,3],
    [2,1,1,2,2,1,1,2],
    [3,2,2,3,3,2,2,3],
])
def banner_top(): return enc([   # palette 7 (purple banner)
    [3,3,3,3,3,3,3,3],
    [3,2,2,2,2,2,2,3],
    [3,2,1,3,3,1,2,3],
    [3,2,3,2,2,3,2,3],
    [3,2,1,3,3,1,2,3],
    [3,2,2,2,2,2,2,3],
    [3,2,2,2,2,2,2,3],
    [3,3,3,3,3,3,3,3],
])
def banner_bot(): return enc([   # palette 7
    [3,2,2,2,2,2,2,3],
    [3,2,1,1,1,1,2,3],
    [3,2,2,2,2,2,2,3],
    [0,3,2,2,2,2,3,0],
    [0,0,3,2,2,3,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0],
])
def gate(): return enc([   # palette 1 (wood/brown)
    [3,3,3,3,3,3,3,3],
    [3,2,3,2,3,2,3,3],
    [2,3,2,3,2,3,2,3],
    [3,2,3,2,3,2,3,2],
    [2,3,2,3,2,3,2,3],
    [3,2,3,2,3,2,3,2],
    [3,3,3,2,2,3,3,3],
    [3,3,3,3,3,3,3,3],
])
def torch(): return enc([   # palette 2 (gold flame)
    [0,0,0,3,0,0,0,0],
    [0,0,3,2,3,0,0,0],
    [0,3,2,1,2,3,0,0],
    [0,3,2,2,2,3,0,0],
    [0,0,3,3,3,0,0,0],
    [0,0,0,1,0,0,0,0],
    [0,0,0,1,0,0,0,0],
    [0,0,1,1,1,0,0,0],
])

# ── UI tiles ──────────────
def ui_blank():      return enc([[0]*8]*8)
def heart_full():    return enc([
    [0,3,3,0,0,3,3,0],[3,2,2,3,3,2,2,3],
    [3,2,2,2,2,2,2,3],[3,2,2,2,2,2,2,3],
    [0,3,2,2,2,2,3,0],[0,0,3,2,2,3,0,0],
    [0,0,0,3,3,0,0,0],[0,0,0,0,0,0,0,0],
])
def heart_empty():   return enc([
    [0,3,3,0,0,3,3,0],[3,1,1,3,3,1,1,3],
    [3,1,1,1,1,1,1,3],[3,1,1,1,1,1,1,3],
    [0,3,1,1,1,1,3,0],[0,0,3,1,1,3,0,0],
    [0,0,0,3,3,0,0,0],[0,0,0,0,0,0,0,0],
])
def carrot_icon_bg(): return enc([   # palette 2
    [0,0,0,3,3,0,0,0],
    [0,0,3,3,3,3,0,0],
    [0,0,2,3,2,2,0,0],
    [0,0,2,3,3,2,0,0],
    [0,0,0,3,3,0,0,0],
    [0,0,0,2,3,0,0,0],
    [0,0,0,1,2,0,0,0],
    [0,0,0,0,1,0,0,0],
])
def star_icon_bg():  return enc([
    [0,0,0,2,2,0,0,0],[0,0,2,3,3,2,0,0],
    [0,2,3,3,3,3,2,0],[2,3,3,1,1,3,3,2],
    [2,3,1,3,3,1,3,2],[0,2,3,3,3,3,2,0],
    [0,0,2,0,0,2,0,0],[0,0,0,0,0,0,0,0],
])
def border_h():      return enc([
    [0]*8,[0]*8,[0]*8,
    [3,3,3,3,3,3,3,3],[3,3,3,3,3,3,3,3],
    [0]*8,[0]*8,[0]*8,
])
def arrow_right():   return enc([
    [0,0,1,0,0,0,0,0],[0,0,1,1,0,0,0,0],
    [0,0,1,2,1,0,0,0],[1,1,2,2,2,1,0,0],
    [1,1,2,2,2,1,0,0],[0,0,1,2,1,0,0,0],
    [0,0,1,1,0,0,0,0],[0,0,1,0,0,0,0,0],
])
def arrow_left():    return enc([
    [0,0,0,0,1,0,0,0],[0,0,0,1,1,0,0,0],
    [0,0,1,2,1,0,0,0],[0,1,2,2,2,1,1,0],
    [0,1,2,2,2,1,1,0],[0,0,1,2,1,0,0,0],
    [0,0,0,1,1,0,0,0],[0,0,0,0,1,0,0,0],
])
def arrow_up():      return enc([
    [0,0,0,1,0,0,0,0],[0,0,1,2,1,0,0,0],
    [0,1,2,2,2,1,0,0],[1,2,2,2,2,2,1,0],
    [0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],
    [0,0,1,2,1,0,0,0],[0,0,1,1,1,0,0,0],
])
def arrow_down():    return enc([
    [0,0,1,1,1,0,0,0],[0,0,1,2,1,0,0,0],
    [0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],
    [1,2,2,2,2,2,1,0],[0,1,2,2,2,1,0,0],
    [0,0,1,2,1,0,0,0],[0,0,0,1,0,0,0,0],
])

# IP-1081 (FS-108/FR-2330, GDS-08 section 10): maze-blocked edge indicator -- a short
# broken/dashed bar, two segments with a visible gap, silhouette-distinct from
# the solid filled-triangle arrows above (not a recolor). Reuses palette 2
# (UI/gold) via the same _arrow_write-shaped write IP-1082's render branch
# performs -- these functions supply pixel pattern only, no palette here.
def blocked_up():    return enc([
    [0,0,1,1,1,1,0,0],[0,0,1,2,2,1,0,0],
    [0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0],
    [0,0,1,2,2,1,0,0],[0,0,1,1,1,1,0,0],
])
def blocked_down():  return enc([
    [0,0,1,1,1,1,0,0],[0,0,1,2,2,1,0,0],
    [0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0],
    [0,0,1,2,2,1,0,0],[0,0,1,1,1,1,0,0],
])
def blocked_left():  return enc([
    [0,0,0,0,0,0,0,0],[1,1,0,0,0,0,1,1],
    [1,2,0,0,0,0,2,1],[0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0],[1,2,0,0,0,0,2,1],
    [1,1,0,0,0,0,1,1],[0,0,0,0,0,0,0,0],
])
def blocked_right(): return enc([
    [0,0,0,0,0,0,0,0],[1,1,0,0,0,0,1,1],
    [1,2,0,0,0,0,2,1],[0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0],[1,2,0,0,0,0,2,1],
    [1,1,0,0,0,0,1,1],[0,0,0,0,0,0,0,0],
])

# Digits 0-9
_DIG = [
    [[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[1,2,1,1,2,1,0,0],[1,2,1,1,2,1,0,0],
     [1,2,1,1,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    [[0,0,1,2,1,0,0,0],[0,1,2,2,1,0,0,0],[1,1,2,2,1,0,0,0],[0,0,1,2,1,0,0,0],
     [0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,1,1,2,1,1,0,0],[0]*8],
    [[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[0,0,0,1,2,1,0,0],[0,0,1,2,1,0,0,0],
     [0,1,2,1,0,0,0,0],[1,2,1,1,1,1,0,0],[1,1,1,1,1,1,0,0],[0]*8],
    [[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[0,0,0,2,2,1,0,0],[0,1,1,2,2,1,0,0],
     [0,0,0,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    [[0,0,1,2,1,0,0,0],[0,1,2,2,1,0,0,0],[1,2,1,2,1,0,0,0],[1,1,1,2,1,1,0,0],
     [1,2,2,2,2,1,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0]*8],
    [[1,1,1,1,1,1,0,0],[1,2,2,2,2,1,0,0],[1,2,1,1,1,0,0,0],[1,2,2,2,1,0,0,0],
     [0,0,0,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    [[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[1,2,1,1,0,0,0,0],[1,2,2,1,1,0,0,0],
     [1,2,1,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    [[1,1,1,1,1,1,0,0],[1,2,2,2,2,1,0,0],[0,0,0,2,2,1,0,0],[0,0,1,2,1,0,0,0],
     [0,1,2,1,0,0,0,0],[0,1,2,1,0,0,0,0],[0,1,2,1,0,0,0,0],[0]*8],
    [[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,2,2,1,0,0,0],
     [1,2,2,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    [[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,2,2,1,0,0],
     [0,0,0,2,2,1,0,0],[1,2,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
]
def digit_tile(n): return enc(_DIG[n])

# Font A-Z + punctuation
_FONT = {
    'A':[[0,0,1,1,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0]*8],
    'B':[[0,1,1,1,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,2,2,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    'C':[[0,0,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,1,0,0],[0,1,2,1,1,1,0,0],[0,1,2,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,0,1,1,1,1,0,0],[0]*8],
    'D':[[0,1,1,1,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,1,1,1,0,0,0],[0]*8],
    'E':[[0,1,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,1,1,1,1,0,0],[0]*8],
    'F':[[0,1,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,1,1,0,0],[0,1,2,1,1,1,0,0],[0,1,1,0,0,0,0,0],[0]*8],
    'G':[[0,0,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,1,0,0],[0,1,2,1,2,2,1,0],[0,1,2,1,1,2,1,0],[0,1,2,2,2,2,1,0],[0,0,1,1,1,1,0,0],[0]*8],
    'H':[[0,1,1,0,1,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,1,0,1,1,0,0],[0]*8],
    'I':[[0,1,1,1,1,1,0,0],[0,1,2,2,2,1,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,1,1,1,1,0,0],[0]*8],
    'J':[[0,0,0,1,1,1,0,0],[0,0,0,1,2,1,0,0],[0,0,0,1,2,1,0,0],[0,0,0,1,2,1,0,0],[0,1,1,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,0,1,1,1,0,0,0],[0]*8],
    'K':[[0,1,1,0,1,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,1,0,0,0],[0,1,2,1,0,0,0,0],[0,1,2,2,1,0,0,0],[0,1,2,1,2,1,0,0],[0,1,1,0,1,1,0,0],[0]*8],
    'L':[[0,1,1,0,0,0,0,0],[0,1,2,1,0,0,0,0],[0,1,2,1,0,0,0,0],[0,1,2,1,0,0,0,0],[0,1,2,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,1,1,1,1,0,0],[0]*8],
    'M':[[1,1,0,0,0,1,1,0],[1,2,1,0,1,2,1,0],[1,2,2,1,2,2,1,0],[1,2,1,2,1,2,1,0],[1,2,1,1,1,2,1,0],[1,2,1,0,1,2,1,0],[1,1,0,0,0,1,1,0],[0]*8],
    'N':[[0,1,1,0,1,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,1,0,1,1,0,0],[0]*8],
    'O':[[0,0,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,2,1,0],[0,1,2,1,1,2,1,0],[0,1,2,1,1,2,1,0],[0,1,2,2,2,2,1,0],[0,0,1,1,1,1,0,0],[0]*8],
    'P':[[0,1,1,1,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,1,0,0,0],[0,1,2,1,0,0,0,0],[0,1,1,0,0,0,0,0],[0]*8],
    'Q':[[0,0,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,2,1,0],[0,1,2,1,1,2,1,0],[0,1,2,1,2,2,1,0],[0,1,2,2,2,1,0,0],[0,0,1,1,1,2,1,0],[0]*8],
    'R':[[0,1,1,1,1,0,0,0],[0,1,2,2,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,1,2,2,1,0,0,0],[0,1,2,1,2,1,0,0],[0,1,1,0,1,1,0,0],[0]*8],
    'S':[[0,0,1,1,1,1,0,0],[0,1,2,2,2,2,1,0],[0,1,2,1,1,1,0,0],[0,0,1,2,2,1,0,0],[0,0,0,1,2,2,1,0],[0,1,2,2,2,2,1,0],[0,0,1,1,1,1,0,0],[0]*8],
    'T':[[1,1,1,1,1,1,1,0],[1,2,2,2,2,2,1,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,1,1,0,0,0],[0]*8],
    'U':[[0,1,1,0,1,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,1,2,2,2,1,0,0],[0,0,1,1,1,0,0,0],[0]*8],
    'V':[[1,1,0,0,0,1,1,0],[1,2,1,0,1,2,1,0],[1,2,1,0,1,2,1,0],[0,1,2,1,2,1,0,0],[0,1,2,1,2,1,0,0],[0,0,1,2,1,0,0,0],[0,0,1,1,1,0,0,0],[0]*8],
    'W':[[1,1,0,0,0,1,1,0],[1,2,1,0,1,2,1,0],[1,2,1,0,1,2,1,0],[1,2,1,1,1,2,1,0],[1,2,2,1,2,2,1,0],[1,2,1,0,1,2,1,0],[1,1,0,0,0,1,1,0],[0]*8],
    'X':[[1,1,0,0,0,1,1,0],[1,2,1,0,1,2,1,0],[0,1,2,1,2,1,0,0],[0,0,1,2,1,0,0,0],[0,1,2,1,2,1,0,0],[1,2,1,0,1,2,1,0],[1,1,0,0,0,1,1,0],[0]*8],
    'Y':[[1,1,0,0,0,1,1,0],[1,2,1,0,1,2,1,0],[0,1,2,1,2,1,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,1,1,0,0,0],[0]*8],
    'Z':[[1,1,1,1,1,1,1,0],[1,2,2,2,2,2,1,0],[0,0,0,0,1,2,1,0],[0,0,0,1,2,1,0,0],[0,0,1,2,1,0,0,0],[1,2,2,2,2,2,1,0],[1,1,1,1,1,1,1,0],[0]*8],
    ' ':[[0]*8]*8,
    '.':[[0]*8]*5+[[0,0,1,1,0,0,0,0],[0,0,1,1,0,0,0,0],[0]*8],
    '!':[[0,0,1,1,0,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,1,2,1,0,0,0],[0,0,0,1,0,0,0,0],[0]*8,[0,0,1,1,0,0,0,0],[0]*8],
    '?':[[0,1,1,1,1,0,0,0],[1,2,2,2,2,1,0,0],[0,0,0,1,2,1,0,0],[0,0,1,2,1,0,0,0],[0,0,1,1,0,0,0,0],[0]*8,[0,0,1,1,0,0,0,0],[0]*8],
    ',':[[0]*8]*5+[[0,0,1,1,0,0,0,0],[0,0,1,1,0,0,0,0],[0,0,1,0,0,0,0,0]],
    "'":[[0,0,1,1,0,0,0,0],[0,0,1,1,0,0,0,0]]+[[0]*8]*6,
    '-':[[0]*8]*3+[[0,1,1,1,1,1,0,0]]+[[0]*8]*4,
    ':':[[0]*8]+[[0,0,1,1,0,0,0,0],[0,0,1,1,0,0,0,0]]+[[0]*8]*2+[[0,0,1,1,0,0,0,0],[0,0,1,1,0,0,0,0],[0]*8],
}
def font_tile(c): return enc(_FONT.get(c, _FONT[' ']))

# ── build_tile_data ────────────────────────────────────────
# IP-9150: the emitted array is trimmed to TILE_DATA_TILES slots (was a
# fixed 256). Highest used index is TL_TORCH = 181; 184 = that ceiling
# rounded up to a multiple-of-8 boundary, leaving two spare slots before
# this constant needs bumping. asm_game.py's boot-time tile-copy count
# references this same constant, so the two ends of the copy can never
# silently desync; put() asserts every write stays below the boundary.
TILE_DATA_TILES = 184

def build_tile_data():
    data = bytearray(TILE_DATA_TILES * 16)
    def put(idx, tile):
        assert idx < TILE_DATA_TILES, (
            f"tile index {idx:#x} >= TILE_DATA_TILES ({TILE_DATA_TILES}) -- "
            "bump TILE_DATA_TILES in tiles.py (IP-9150 trim boundary)")
        for i, b in enumerate(tile):
            data[idx * 16 + i] = b

    # OBJ
    put(TL_BUNNY_T_F1, bunny_top_f1())
    put(TL_BUNNY_B_F1, bunny_bot_f1())
    put(TL_BUNNY_T_F2, bunny_top_f1())   # head static
    put(TL_BUNNY_B_F2, bunny_bot_f2())
    put(TL_CARROT,     carrot_obj())
    put(TL_STAR,       star_obj())
    put(TL_FLOWER_OBJ, flower_obj())
    # 8x16 OBJ mode: write blank "bottom half" tiles at 0x05, 0x07, 0x09
    put(TL_BLANK_OBJ,  ui_blank())
    put(0x07,          ui_blank())
    put(0x09,          ui_blank())
    # IP-1125 (combat sub-mode): mob + projectile, each top-art/blank-bottom
    put(TL_MOB,             mob_obj())
    put(TL_MOB_BOT,         ui_blank())
    put(TL_PROJECTILE,      projectile_obj())
    put(TL_PROJECTILE_BOT,  ui_blank())
    put(TL_TREASURE_BIG,     treasure_big_top())
    put(TL_TREASURE_BIG_BOT, treasure_big_bot())

    # UI
    put(TL_BG_BLANK,     ui_blank())
    put(TL_HEART_FULL,   heart_full())
    put(TL_HEART_EMPTY,  heart_empty())
    put(TL_CARROT_ICON,  carrot_icon_bg())
    put(TL_STAR_ICON_BG, star_icon_bg())
    put(TL_BORDER_H,     border_h())
    put(TL_ARROW_R,      arrow_right())
    put(TL_ARROW_L,      arrow_left())
    put(TL_ARROW_U,      arrow_up())
    put(TL_ARROW_D,      arrow_down())
    put(TL_BLOCKED_U,    blocked_up())
    put(TL_BLOCKED_D,    blocked_down())
    put(TL_BLOCKED_L,    blocked_left())
    put(TL_BLOCKED_R,    blocked_right())

    # Digits + font
    for n in range(10):
        put(TL_DIGIT_0 + n, digit_tile(n))
    for c in _FONT:
        put(char_to_tile(c), enc(_FONT[c]))

    # Beach
    put(TL_SAND,         sand_plain())
    put(TL_SAND_RIPPLE,  sand_ripple())
    put(TL_WATER_TOP,    water_top())
    put(TL_WATER_MID,    water_mid())
    put(TL_PALM_TOP,     palm_top())
    put(TL_PALM_BOT,     palm_bot())
    put(TL_SHELL,        shell())
    # Forest
    put(TL_GRASS,        grass_tile())
    put(TL_GRASS_TUFT,   grass_tuft())
    put(TL_TREE_TOP,     tree_top())
    put(TL_TREE_BOT,     tree_bot())
    put(TL_MUSHROOM,     mushroom())
    put(TL_LOG,          log_tile())
    # Mountain
    put(TL_SNOW,         snow_plain())
    put(TL_SNOW_BUMP,    snow_bump())
    put(TL_PEAK_TOP,     peak_top())
    put(TL_PEAK_BOT,     peak_bot())
    put(TL_ROCK_BIG,     rock_big())
    put(TL_ICICLE,       icicle())
    # Lake
    put(TL_WATER_DEEP,   water_deep())
    put(TL_WATER_RIPPLE, water_ripple())
    put(TL_LILYPAD,      lilypad())
    put(TL_REED,         reed())
    put(TL_FISH,         fish())
    put(TL_PIER,         pier())
    # Village
    put(TL_COBBLE,       cobble())
    put(TL_COBBLE_VAR,   cobble_var())
    put(TL_HOUSE_TOP,    house_top())
    put(TL_HOUSE_BOT,    house_bot())
    put(TL_LANTERN,      lantern())
    put(TL_FENCE,        fence())
    # Cave
    put(TL_CAVE_FLOOR,   cave_floor())
    put(TL_CAVE_BUMP,    cave_bump())
    put(TL_CAVE_WALL,    cave_wall())
    put(TL_CRYSTAL,      crystal())
    put(TL_DRIP,         drip())
    put(TL_BAT,          bat())
    # Desert
    put(TL_DUNE,         dune())
    put(TL_DUNE_BUMP,    dune_bump())
    put(TL_CACTUS_TOP,   cactus_top())
    put(TL_CACTUS_BOT,   cactus_bot())
    put(TL_BONES,        bones())
    put(TL_PYRAMID,      pyramid())
    # Plains
    put(TL_PLAIN_GRASS,  plain_grass())
    put(TL_FLOWER_RED,   flower_red())
    put(TL_FLOWER_BLUE,  flower_blue())
    put(TL_FLOWER_YEL,   flower_yel())
    put(TL_BUTTERFLY,    butterfly())
    put(TL_TALL_GRASS,   tall_grass())
    # Castle
    put(TL_CASTLE_BRICK, castle_brick())
    put(TL_CASTLE_GOLD,  castle_gold())
    put(TL_BANNER_TOP,   banner_top())
    put(TL_BANNER_BOT,   banner_bot())
    put(TL_GATE,         gate())
    put(TL_TORCH,        torch())

    return data

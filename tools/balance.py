"""
balance.py - every number that sets how Adventure mode's fighting and growth
feel. build.py writes these into src/gen/data.inc, and tools/montecarlo.py and
tests/playtest.py use the same values, so tuning happens in one place.

Frames are 1/60 s. Distances are pixels.
"""

# ---- how hard a screen is: its tier grows with distance from the start
TIER_STEP = 5                   # screens per tier, counted out from (0, 0)
NUM_TIERS = 6
CRITTER_HP = [2, 3, 5, 7, 9, 12]        # per tier
STARS_PER_CALM = [1, 1, 2, 2, 3, 3]     # stars (experience) for calming one
REST_BY_TIER = [90, 80, 70, 60, 50, 40] # frames a critter rests after a leap

# ---- levels: one skill point each (Diablo 2 style), stars needed per level
MAX_LEVEL = 20
# Tuned with tools/montecarlo.py and the bots: a careful player reaches about
# level 10 in 20 minutes and level 20 in one to two hours. Each entry fits a byte.
LEVEL_NEED = [0] + [6 + 3 * lv + lv * lv // 3 for lv in range(1, MAX_LEVEL)]   # to go from lv to lv+1
TIER2_LEVEL = 3                 # the middle row of the tree opens at level 3
TIER3_LEVEL = 6                 # the bottom row at level 6
MAX_RANK = 3

# ---- shots
SHOT_LIFE = 28                  # frames (about 84 pixels)
PIERCE_LIFE = 8                 # more frames per rank of PIERCE
HOMING_LIFE = 10
FIRE_CD = 16                    # frames between shots
QUICK_CD = 3                    # fewer frames per rank of QUICK PAW
MIN_CD = 4
MAX_SHOTS = 6
SHOT_HIT = 11                   # how near a shot's centre must come to a critter's

# ---- weapons from balloons: 0 seed (start), 1 spread, 2 rapid, 3 homing
WEAPON_LETTERS = '.SRH'
BALLOON_ODDS = 4                # 1 in this many screens with a carrot has a balloon
BALLOON_RISE = 3                # frames per pixel up
BALLOON_DELAY = 30              # frames before it starts rising

# ---- guard and speed
BUBBLE_BLINK = 30               # frames of blinking after a bubble pops
MEND_TIME = [150, 120, 90, 60]  # x4 frames to refill one bubble, by MEND rank
ZOOM_BITS = [0b0000, 0b0001, 0b0101, 0b0111]   # an extra pixel on these frames (frame & 3)
HOP_RATE = [0, 205, 160, 128]   # 0 = a 16-frame hop; else the hop ticks when this overflows
MAGNET_RANGE = [0, 24, 40, 56]

# The skill tree: three branches of three, top to bottom. Index = branch * 3 + tier.
SKILLS = [
    ('BIG',    'BIG SEED',  'DAMAGE +1 A RANK'),
    ('QUICK',  'QUICK PAW', 'FIRE FASTER'),
    ('PIERCE', 'PIERCE',    'GOES THROUGH. FARTHER'),
    ('BUBBLE', 'BUBBLE',    'BLOCKS 1 HIT A RANK'),
    ('MEND',   'MEND',      'BUBBLES REFILL FASTER'),
    ('THORNS', 'THORNS',    'LEAPERS GET HURT'),
    ('ZOOM',   'ZOOM',      'WALK FASTER'),
    ('HOP',    'BIG HOP',   'LONGER SAFE HOPS'),
    ('MAGNET', 'MAGNET',    'PULLS CARROTS NEAR'),
]
BRANCHES = ['POWER', 'GUARD', 'SPEED']
SK_BIG, SK_QUICK, SK_PIERCE, SK_BUBBLE, SK_MEND, SK_THORNS, SK_ZOOM, SK_HOP, SK_MAGNET = range(9)


def fire_cd(quick, weapon, wlevel):
    cd = FIRE_CD - QUICK_CD * quick
    if weapon == 2:
        cd = cd - cd // 4 if wlevel == 1 else cd // 2
    return max(MIN_CD, cd)


def damage(big, weapon, wlevel):
    return 1 + big + (1 if weapon == 1 and wlevel == 3 else 0)


def shots_per_volley(weapon, wlevel):
    if weapon == 1:
        return 3 if wlevel == 1 else 5
    if weapon == 3:
        return wlevel
    return 1


def thorns_damage(thorns, big):
    return thorns + big if thorns else 0


def tier(x, y):
    def d(v):
        v &= 0xFF
        return min(v, 256 - v)
    return min(NUM_TIERS - 1, max(d(x), d(y)) // TIER_STEP)

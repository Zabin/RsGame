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
# Tuned with the bots and tools/montecarlo.py: a careful player reaches level
# 20 in an hour or more, whatever order it spends its points in (David, Dec 22:
# "Slow it to an hour or more"). Until then each step was 6 + 3lv + lv*lv//3:
# now it is 1.35 times that and 5 stars a level more, at most a byte (255).
LEVEL_NEED = [0] + [min(255, (6 + 3 * lv + lv * lv // 3) * 27 // 20 + 5 * lv)
                    for lv in range(1, MAX_LEVEL)]   # to go from lv to lv+1
TIER2_LEVEL = 3                 # the middle row of the tree opens at level 3
TIER3_LEVEL = 6                 # the bottom row at level 6
MAX_RANK = 3

# ---- habits: how each biome's critter differs (chicks have none that matter)
GOAT_LEAP = 24                  # frames a goat's leap lasts (others 16)
CAT_CREEP = 60                  # how near the bunny may be before a cat creeps closer
CAT_SPOT = 28                   # ... and how near before it warns
NIGHT_LESS = 12                 # every critter notices from this much less far at night
FLEE_LEN = 32                   # frames a mouse runs away before it turns
FLEE_TURN = 76                  # it only turns on a bunny this near
CURL_OPEN = 32                  # a hedgehog uncurls this many frames before it moves on

# ---- sleepy giants, in some rooms far from home
GIANT_FAR = 8                   # screens out before there are any
GIANT_ODDS = 3                  # 1 room in this many out there
GIANT_HP = 6                    # times a critter's hit points (every bubble of a wide burst hits it,
                                # so with 3 it was calm as soon as one critter)
GIANT_STARS = 4                 # times a critter's stars
GIANT_WARN = 72                 # frames it warns for
GIANT_AIM = 20                  # frames before the leap at which it picks where to
GIANT_SPOT = 52
GIANT_HIT = 15                  # how near its middle must land to bump the bunny
GIANT_SHOT = 18                 # how near a shot must come

# ---- shots
MAX_SHOTS = 6
SHOT_HIT = 11                   # how near a shot's centre must come to a critter's
# A shot steps about 3 pixels a frame (4.5 for a fast one).

# ---- weapons: the bubble wand to start, and three styles learnt in the tree's
# WEAPON branch. Each rank is (frames between volleys, frames a shot lives,
# calm per hit, directions in sixteenths from the aim, wobble, fast, pierce).
# Wobble turns some shots a sixteenth either way, in a fixed pattern.
WEAPONS = ['WAND', 'PUFF', 'FIZZ', 'ACORN']
WEAPON_LETTERS = '.PFA'
_WAND = (16, 28, 1, [0], 0, 0, 0)
WEAPON_RANKS = {
    0: [_WAND] * 4,
    # dandelion puff: a short, wide burst. Strong up close, nothing far off.
    1: [_WAND, (24, 12, 1, [-1, 0, 1], 0, 0, 0),
        (18, 14, 1, [-2, -1, 0, 1, 2], 0, 0, 0),
        (13, 14, 1, [-2, -1, 0, 1, 2], 0, 0, 0)],
    # fizz: soda bubbles, fast and wobbly. Many miss from far away.
    2: [_WAND, (10, 26, 1, [0], 1, 0, 0),
        (7, 28, 1, [0], 1, 0, 0),
        (5, 30, 1, [0], 1, 0, 0)],
    # acorn: slow, straight, far and strong; it goes through at rank 3.
    3: [_WAND, (40, 32, 3, [0], 0, 1, 0),
        (34, 32, 4, [0], 0, 1, 0),
        (28, 32, 5, [0], 0, 1, 1)],
}
WOBBLE = [0, 0, 1, 0, 0, -1] * 2 + [0, 0, 1, -1]   # FIZZ: each shot in turn (10 of 16 go straight)

# ---- balloons: a gift of stars
BALLOON_ODDS = 4                # 1 in this many screens with a carrot has a balloon
BALLOON_RISE = 3                # frames per pixel up
BALLOON_DELAY = 30              # frames before it starts rising
GIFT_STARS = [3, 4, 6, 8, 10, 12]   # stars in a gift, by tier

# ---- guard and speed
BUBBLE_BLINK = 30               # frames of blinking after a bubble pops
MEND_TIME = [150, 120, 90, 60]  # x4 frames to refill one bubble, by MEND rank
ZOOM_BITS = [0b0000, 0b0001, 0b0101, 0b0111]   # an extra pixel on these frames (frame & 3)
HOP_RATE = [0, 205, 160, 128]   # 0 = a 16-frame hop; else the hop ticks when this overflows
MAGNET_RANGE = [0, 24, 40, 56]

# The skill tree: three branches of three, top to bottom. Index = branch * 3 + tier.
SKILLS = [
    ('PUFF',   'PUFF',      'CLOSE WIDE BURST'),
    ('FIZZ',   'FIZZ',      'FAST BUT WOBBLY'),
    ('ACORN',  'ACORN',     'FAR STRONG BUT SLOW'),
    ('BUBBLE', 'BUBBLE',    'BLOCKS 1 HIT A RANK'),
    ('MEND',   'MEND',      'BUBBLES COME BACK'),
    ('THORNS', 'THORNS',    'LEAPERS GET HURT'),
    ('ZOOM',   'ZOOM',      'WALK FASTER'),
    ('HOP',    'BIG HOP',   'LONGER SAFE HOPS'),
    ('MAGNET', 'MAGNET',    'PULLS CARROTS NEAR'),
]
BRANCHES = ['WEAPON', 'GUARD', 'SPEED']
# What each rank of a skill gives, shown on the tree under the effect line.
# Ranks 1-3 are what the NEXT point buys; the last entry shows once mastered.
RANK_TEXTS = [
    ['3 SEEDS', '5 SEEDS WIDER', '5 SEEDS FASTER', 'ALL RANKS LEARNED'],
    ['QUICK SPRAY', 'FASTER SPRAY', 'FASTEST SPRAY', 'ALL RANKS LEARNED'],
    ['STRONG SHOT', 'STRONGER SHOT', 'GOES THROUGH', 'ALL RANKS LEARNED'],
    ['1 BUBBLE', '2 BUBBLES', '3 BUBBLES', 'ALL RANKS LEARNED'],
    ['BACK IN 8 SEC', 'BACK IN 6 SEC', 'BACK IN 4 SEC', 'ALL RANKS LEARNED'],
    ['LEAPER CALMS 2', 'LEAPER CALMS 3', 'LEAPER CALMS 5', 'ALL RANKS LEARNED'],
    ['A BIT FASTER', 'FASTER', 'MUCH FASTER', 'ALL RANKS LEARNED'],
    ['LONGER HOP', 'LONGER STILL', 'LONGEST HOP', 'ALL RANKS LEARNED'],
    ['SMALL PULL', 'WIDER PULL', 'BIG PULL', 'ALL RANKS LEARNED'],
]

SK_PUFF, SK_FIZZ, SK_ACORN, SK_BUBBLE, SK_MEND, SK_THORNS, SK_ZOOM, SK_HOP, SK_MAGNET = range(9)
THORNS_DAMAGE = [0, 2, 3, 5]


def weapon(w, rank):
    """(cooldown, life, damage, directions, wobble, fast, pierce) of weapon w at a rank."""
    return WEAPON_RANKS[w][rank if w else 0]


def thorns_damage(thorns):
    return THORNS_DAMAGE[thorns]


def tier(x, y):
    def d(v):
        v &= 0xFF
        return min(v, 256 - v)
    return min(NUM_TIERS - 1, max(d(x), d(y)) // TIER_STEP)


for _name, _, _effect in SKILLS:
    assert len(_name) <= 6 and len(_effect) <= 20, (_name, _effect)

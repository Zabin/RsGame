"""
test_game.py - plays BunnyQuest.gbc headlessly in PyBoy and checks it.

    python3 tools/build.py && python3 tests/test_game.py

Needs: pip install pyboy
Each check prints PASS or FAIL; the script exits non-zero if any fail.
"""

import json
import os
import random
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import art  # noqa: E402
import worldref  # noqa: E402
import balance  # noqa: E402
from pyboy import PyBoy  # noqa: E402

ROM = os.path.join(ROOT, 'BunnyQuest.gbc')
SYMS = json.load(open(os.path.join(ROOT, 'BunnyQuest.sym.json')))
TMP = os.environ.get("BQ_SHOTS") or tempfile.mkdtemp(prefix="bunnyquest-")
results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{detail}]'))


class Game:
    """One boot of the game. keep_save=True reuses the battery file."""

    def __init__(self, keep_save=False, cgb=True):
        self.path = os.path.join(TMP, 'BunnyQuest.gbc')
        shutil.copy(ROM, self.path)
        if not keep_save and os.path.exists(self.path + '.ram'):
            os.remove(self.path + '.ram')
        self.pb = PyBoy(self.path, window='null', sound_emulated=False, cgb=cgb)
        self.pb.set_emulation_speed(0)
        self.m = self.pb.memory
        self.tick(120)              # the boot ROM takes about 70 frames

    def __getitem__(self, name):
        return self.m[SYMS[name]]

    def __setitem__(self, name, value):
        self.m[SYMS[name]] = value

    def tick(self, n=1):
        for _ in range(n):
            self.pb.tick()

    def between_frames(self, fn):
        """Run fn while the game waits for VBlank, so its RAM writes cannot land
        between the game loading a value and storing it back."""
        done = []

        def hook(_):
            if not done:
                fn()
                done.append(1)
        self.pb.hook_register(0, SYMS['WaitVBlank'], hook, None)
        for _ in range(8):              # making a block of the world maze takes 3 frames
            self.pb.tick()
            if done:
                break
        self.pb.hook_deregister(0, SYMS['WaitVBlank'])
        assert done, 'the game never reached WaitVBlank'

    def press(self, button, frames=2):
        self.pb.button_press(button)
        self.tick(frames)
        self.pb.button_release(button)
        self.tick(1)

    def hold(self, button, frames):
        self.pb.button_press(button)
        self.tick(frames)
        self.pb.button_release(button)

    def together(self, buttons, frames):
        for b in buttons:
            self.pb.button_press(b)
            self.tick(1)
        self.tick(frames)
        for b in buttons:
            self.pb.button_release(b)
        self.tick(1)

    def open_map(self):
        """Select: a tap in Adventure, 1.5 seconds in Cuddle."""
        self.press('select', 2 if self['wMode'] else 91)
        for _ in range(40):             # the world maze's walls: up to four blocks to make
            if self['wGameState'] != 1 and self.m[0xFF40] & 0x80:
                break
            self.tick()

    def guarded(self):
        return self['wMode'] == 0 and self['wHasSave'] == 1

    def choose(self, button):
        """A direction on the title: held for a second while a Cuddle world is picked."""
        self.press(button, 62 if self.guarded() else 2)

    def new_world(self):
        self.together(['select', 'start'] if self.guarded() else ['select'], 250)

    def seed(self):
        return self['wSeedHi'] << 8 | self['wSeedLo']

    def set_seed(self, seed):
        def put():
            self['wSeedHi'], self['wSeedLo'] = seed >> 8, seed & 0xFF
            self['wMusBiome'] = 0xFE    # force the music to be made again
        self.between_frames(put)

    def cells(self):
        return [self.m[SYMS['wCells'] + i] for i in range(80)]

    def melody(self):
        return [self.m[SYMS['wMelody'] + i] for i in range(32)]

    def go_to(self, x, y):
        """Enter screen (x, y) by walking in from the left edge."""
        def place():
            self['wRegionX'], self['wRegionY'] = (x - 1) & 0xFF, y & 0xFF
            self['wPlayerX'], self['wPlayerY'] = 144, 56
        self.between_frames(place)
        self.pb.button_press('right')
        for _ in range(10):             # a frame or two can go on redrawing
            self.tick()
            if (self['wRegionX'], self['wRegionY']) == (x & 0xFF, y & 0xFF):
                break
        self.pb.button_release('right')
        self.tick(8)                    # the redraw starts a frame or two later (after
                                        # three more if a block of the world maze is made)
        self.settle()
        self.tick(2)

    def settle(self, limit=90):
        """Let a smooth scroll, or a redraw with the LCD off, finish."""
        def idle():
            return self['wScrollDir'] == 0 and self.m[0xFF40] & 0x80
        for _ in range(limit):
            if idle():
                return True
            self.tick()
        return bool(idle())

    def stop(self, save=True):
        self.pb.stop(save=save)


def old_save(g, magic, size, junk=0x55):
    """The battery file as an older version would have left it: one save at the
    start, junk after its end, and no players."""
    ram = open(g.path + '.ram', 'rb').read()
    old = bytearray([junk]) * len(ram)
    old[0:4] = magic
    old[4:4 + size] = ram[4:4 + size]
    return old


def picked_all(g):
    """The carrots each player ever picked, as the garden sees them."""
    at = SYMS['wPickedAll']
    return [int(f'{g.m[at + 2 * p]:02X}{g.m[at + 2 * p + 1]:02X}') for p in range(3)]


def feet_clear(g):
    """The bunny's feet box never overlaps an obstacle."""
    x, y = g['wPlayerX'], g['wPlayerY']
    cells = g.cells()
    for fx, fy in ((x + 3, y + 6), (x + 12, y + 6), (x + 3, y + 15), (x + 12, y + 15)):
        if cells[(fy >> 4) * 10 + (fx >> 4)] >= 2:
            return False
    return True


def tile_text(g, addr, n):
    return [g.m[addr + i] for i in range(n)]


def text_tiles(s):
    import art
    return [art.char_tile(c) for c in s]


# ------------------------------------------------------------------ header
rom = open(ROM, 'rb').read()
check('ROM is 32 KB', len(rom) == 32768, len(rom))
hchk = 0
for a in range(0x134, 0x14D):
    hchk = (hchk - rom[a] - 1) & 0xFF
check('header checksum', rom[0x14D] == hchk)
gchk = sum(b for i, b in enumerate(rom) if i not in (0x14E, 0x14F)) & 0xFFFF
check('global checksum', rom[0x14E] << 8 | rom[0x14F] == gchk)
check('cartridge has battery save RAM', rom[0x147] == 0x03 and rom[0x149] == 0x02)
check('Game Boy Color compatible', rom[0x143] == 0x80)

# ------------------------------------------------------------------ title
g = Game()
check('boots to the title', g['wGameState'] == 0)
check('title text', tile_text(g, 0x9800 + 3 * 32 + 4, 11) == text_tiles('BUNNY QUEST'))
seed = g.seed()
check('seed shown on the title', tile_text(g, 0x9800 + 15 * 32 + 11, 4) ==
      text_tiles(f'{seed:04X}'), f'{seed:04X}')

g.press('start')
g.tick(5)
check('Start begins play', g['wGameState'] == 1)
b, cells, spot = worldref.region(seed, 0, 0)
check('first screen matches the reference generator',
      g['wBiome'] == b and g.cells() == cells and g['wCarrotCell'] == spot)
check('melody matches the reference', g.melody() == worldref.melody(seed, b))
check('bunny starts clear of obstacles', feet_clear(g))

# ------------------------------------------------------------------ many screens
rnd = random.Random(7)
bad = []
for _ in range(40):
    s = rnd.randrange(1, 0x10000)
    x, y = rnd.randrange(256), rnd.randrange(256)
    g.set_seed(s)
    g.go_to(x, y)
    b, cells, spot = worldref.region(s, x, y)
    if (g['wRegionX'], g['wRegionY']) != (x, y) or g['wBiome'] != b or g.cells() != cells \
            or g['wCarrotCell'] != spot or g.melody() != worldref.melody(s, b):
        bad.append((hex(s), x, y))
check('40 random screens and their music match the reference', not bad, bad[:3])

# ------------------------------------------------------------------ the nine biomes
BIOME_SEED = 0x2468
spots = {}
for y in range(0, 256, 4):
    for x in range(0, 256, 4):
        spots.setdefault(worldref.biome_at(BIOME_SEED, x, y), (x, y))
    if len(spots) == worldref.NUM_BIOMES:
        break
check('all nine biomes turn up in a world', sorted(spots) == list(range(9)), sorted(spots))
block_bytes, critter_bytes = art.biome_bytes(), art.critter_bytes()
bad = []
for b in sorted(spots):
    g.set_seed(BIOME_SEED)
    g.go_to(*spots[b])
    vram_blocks = bytes(g.m[0x8000 + art.BLOCK_TILES * 16 + i] for i in range(256))
    vram_critter = bytes(g.m[0x8000 + art.SPR_CRITTER * 16 + i] for i in range(256))
    if g['wBiome'] != b or vram_blocks != block_bytes[b * 256:(b + 1) * 256] \
            or vram_critter != critter_bytes[b * 256:(b + 1) * 256] or not feet_clear(g):
        bad.append(art.BIOMES[b])
    g.tick(20)
    g.pb.screen.image.save(os.path.join(TMP, f'biome-{art.BIOMES[b].lower()}.png'))
check("each biome loads its own blocks and critter", not bad, bad)

# ------------------------------------------------------------------ edges
g.set_seed(0x1234)
g.go_to(10, 10)
g['wPlayerX'], g['wPlayerY'] = 0, 56
g.hold('left', 3)
g.settle()
g.tick(2)
check('walking off the left edge goes one screen left',
      (g['wRegionX'], g['wPlayerX']) == (9, 144) or (g['wRegionX'] == 9 and g['wPlayerX'] >= 142),
      (g['wRegionX'], g['wPlayerX']))
g['wPlayerX'], g['wPlayerY'] = 72, 0
g.hold('up', 3)
g.settle()
g.tick(2)
check('walking off the top goes one screen up', g['wRegionY'] == 9 and g['wPlayerY'] >= 110,
      (g['wRegionY'], g['wPlayerY']))
g['wPlayerX'], g['wPlayerY'] = 72, 112
g.hold('down', 3)
g.settle()
g.tick(2)
check('walking off the bottom goes one screen down', g['wRegionY'] == 10 and g['wPlayerY'] <= 2,
      (g['wRegionY'], g['wPlayerY']))
g.go_to(0, 0)
g['wPlayerX'] = 0
g.hold('left', 3)
g.settle()
g.tick(2)
check('the world goes on past screen 0', g['wRegionX'] == 255)

# ------------------------------------------------------------------ smooth scrolling
def region_on_map(g):
    """The screen's blocks are at its origin in the background map."""
    seed = g['wSeedHi'] << 8 | g['wSeedLo']
    cells = worldref.draw_cells(seed, g['wRegionX'], g['wRegionY'], g.cells(), picked_all(g))
    r0, c0 = g['wOrgRow'], g['wOrgCol']
    bad = []
    for r in range(8):
        for c in range(10):
            row, col = (r0 + 2 * r) % 32, (c0 + 2 * c) % 32
            want = art.BLOCK_TILES + cells[r * 10 + c] * 4
            got = [g.m[0x9800 + rr * 32 + cc] for rr, cc in
                   ((row, col), (row, col + 1), (row + 1, col), (row + 1, col + 1))]
            attr = g.m[1, 0x9800 + row * 32 + col]
            kind = cells[r * 10 + c]
            pal = 2 if kind >= worldref.GARDEN_SPROUT else kind + (1 if kind < 4 else 2)
            if got != [want, want + 1, want + 2, want + 3] or attr != pal:
                bad.append((r, c))
    return bad


SCROLL_SEED = 0x2468
MOVES = {'right': (1, 0, 144, 56), 'left': (-1, 0, 0, 56), 'down': (0, 1, 72, 112), 'up': (0, -1, 72, 0)}
for name, (dx, dy, px, py) in MOVES.items():
    x, y = next((x, y) for y in range(1, 60) for x in range(1, 60)
                if worldref.biome_at(SCROLL_SEED, x, y) == worldref.biome_at(SCROLL_SEED, x + dx, y + dy))
    g.set_seed(SCROLL_SEED)
    g.go_to(x, y)
    g['wJobLate'] = 0
    g.between_frames(lambda: (g.__setitem__('wPlayerX', px), g.__setitem__('wPlayerY', py)))
    g.pb.button_press(name)
    lcd_off, seen = 0, set()
    for _ in range(80):
        g.tick()
        g.pb.button_release(name)
        lcd_off += (g.m[0xFF40] & 0x80) == 0
        seen.add((g.m[0xFF43], g.m[0xFF42]))
        if g['wScrollDir'] == 0 and len(seen) > 1:
            break
    g.tick(2)
    check(f'walking {name} into the same biome scrolls smoothly',
          lcd_off == 0 and len(seen) >= 30 and (g['wRegionX'], g['wRegionY']) == ((x + dx) & 255, (y + dy) & 255),
          (lcd_off, len(seen), g['wRegionX'], g['wRegionY']))
    check(f'after scrolling {name}, the new screen is drawn right', not region_on_map(g), region_on_map(g)[:4])
    check(f'scrolling {name} draws only during VBlank', g['wJobLate'] == 0)
    check(f'after scrolling {name}, the screen matches the reference',
          g.cells() == worldref.region(SCROLL_SEED, (x + dx) & 255, (y + dy) & 255)[1])
g.pb.screen.image.save(os.path.join(TMP, 'after-scroll.png'))

# into another biome: redrawn at once
x, y = next((x, y) for y in range(1, 60) for x in range(1, 60)
            if worldref.biome_at(SCROLL_SEED, x, y) != worldref.biome_at(SCROLL_SEED, x + 1, y))
g.go_to(x, y)
g.between_frames(lambda: (g.__setitem__('wPlayerX', 144), g.__setitem__('wPlayerY', 56)))
g.hold('right', 3)
g.tick(2)
check('walking into another biome changes screen at once',
      g['wRegionX'] == x + 1 and g['wScrollDir'] == 0 and (g['wOrgRow'], g['wOrgCol']) == (0, 0)
      and not region_on_map(g))

# ------------------------------------------------------------------ biome borders
# An edge into another biome shows that biome's ground along it.
def slots_ok(g):
    """The ground tiles of each border's biome are in its slot."""
    bad = []
    seed = g['wSeedHi'] << 8 | g['wSeedLo']
    for slot, border in enumerate(worldref.borders(seed, g['wRegionX'], g['wRegionY'])):
        if border:
            want = block_bytes[border[1] * 256:border[1] * 256 + 64]
            got = bytes(g.m[0x8000 + (art.FRINGE_TILES + slot * 4) * 16 + i] for i in range(64))
            if got != want:
                bad.append(slot)
    return bad


S = SCROLL_SEED
shown = {0: 0, 1: 0}
bad = []
for y in range(0, 24):
    for x in range(0, 24):
        lr, ud = worldref.borders(S, x, y)
        if (lr and not shown[0]) or (ud and not shown[1]) or (lr and ud and shown[0] < 2):
            g.set_seed(S)
            g.go_to(x, y)
            if region_on_map(g) or slots_ok(g):
                bad.append((x, y))
            shown[0] += bool(lr)
            shown[1] += bool(ud)
check('edges into another biome show its ground', not bad and shown[0] and shown[1], (bad, shown))
g.pb.screen.image.save(os.path.join(TMP, 'borders.png'))


def scroll(g, name, px, py):
    g['wJobLate'] = 0
    g.between_frames(lambda: (g.__setitem__('wPlayerX', px), g.__setitem__('wPlayerY', py)))
    g.pb.button_press(name)
    lcd_off, seen = 0, set()
    for _ in range(90):
        g.tick()
        g.pb.button_release(name)
        lcd_off += (g.m[0xFF40] & 0x80) == 0
        seen.add((g.m[0xFF43], g.m[0xFF42]))
        if g['wScrollDir'] == 0 and len(seen) > 1:
            break
    g.tick(2)
    return lcd_off, len(seen)


for name, (dx, dy, px, py) in MOVES.items():
    slot = 0 if dx else 1
    x, y = next((x, y) for y in range(1, 120) for x in range(1, 120)
                if worldref.biome_at(S, x, y) == worldref.biome_at(S, x + dx, y + dy)
                and worldref.borders(S, x + dx, y + dy)[slot] and not worldref.borders(S, x, y)[slot]
                and worldref.borders(S, x, y)[1 - slot] == worldref.borders(S, x + dx, y + dy)[1 - slot])
    g.set_seed(S)
    g.go_to(x, y)
    lcd_off, seen = scroll(g, name, px, py)
    check(f'scrolling {name} to a border loads its ground on the way',
          lcd_off == 0 and seen >= 30 and not region_on_map(g) and not slots_ok(g) and g['wJobLate'] == 0,
          (lcd_off, seen, region_on_map(g)[:3], slots_ok(g), g['wJobLate']))

# two borders of different biomes on one side: one palette, so redrawn at once
x, y = next((x, y) for y in range(1, 120) for x in range(1, 120)
            if worldref.biome_at(S, x, y) == worldref.biome_at(S, x + 1, y)
            and worldref.borders(S, x, y)[1] and worldref.borders(S, x + 1, y)[1]
            and worldref.borders(S, x, y)[1][1] != worldref.borders(S, x + 1, y)[1][1])
g.set_seed(S)
g.go_to(x, y)
lcd_off, seen = scroll(g, 'right', 144, 56)
check('a scroll between two different borders redraws at once instead',
      lcd_off > 0 and (g['wOrgRow'], g['wOrgCol']) == (0, 0) and g['wRegionX'] == x + 1
      and not region_on_map(g) and not slots_ok(g), (lcd_off, x, y, g['wRegionX']))

# ------------------------------------------------------------------ map
g.go_to(20, 20)
g.open_map()
g.tick(10)                      # the map takes a few frames to draw
check('Select opens the map', g['wGameState'] == 2)
bad = []
for j in range(7):
    for i in range(9):
        b = worldref.biome_at(SCROLL_SEED, (20 + i - 4) & 255, (20 + j - 3) & 255)
        addr = 0x9800 + (1 + 2 * j) * 32 + 1 + 2 * i
        if g.m[addr] != art.MAP_TILES + (b % 3) * 4 or g.m[1, addr] != 1 + b // 3:
            bad.append((i, j, b))
check('the map colours the 9x7 nearby screens by biome', not bad, bad[:3])
check('the map shows the best count', tile_text(g, 0x9800 + 15 * 32 + 6, 4) == text_tiles('BEST'))
shown = set()
for _ in range(40):
    g.tick()
    shown.add((g.m[SYMS['ShadowOAM']], g.m[SYMS['ShadowOAM'] + 1]))
check('the bunny blinks in the middle of the map', {y for y, x in shown} == {0, 56 + 16}
      and {x for y, x in shown} == {72 + 8}, shown)
g.pb.screen.image.save(os.path.join(TMP, 'map.png'))
g.press('a')
g.tick(2)
check('any button goes back to the screen', g['wGameState'] == 1 and (g['wRegionX'], g['wRegionY']) == (20, 20)
      and not region_on_map(g))

# ------------------------------------------------------------------ obstacles
g.set_seed(0x4321)
g.go_to(3, 3)
inside = 0
for i in range(2400):
    if i % 40 == 0:
        for btn in ('up', 'down', 'left', 'right'):
            g.pb.button_release(btn)
        for btn in rnd.sample(['up', 'down', 'left', 'right'], rnd.choice([1, 2])):
            g.pb.button_press(btn)
    g.tick()
    if not feet_clear(g):
        inside += 1
for btn in ('up', 'down', 'left', 'right'):
    g.pb.button_release(btn)
check('random walking never enters an obstacle (2400 frames)', inside == 0, inside)

# ------------------------------------------------------------------ hop
g.tick(5)
g.press('a', 1)
check('A starts a hop', 0 < g['wHop'] <= 16, g['wHop'])
g.tick(20)
check('the hop lands', g['wHop'] == 0)

# ------------------------------------------------------------------ carrots
g.set_seed(0x2468)
g.go_to(5, 5)
before = g['wCarrotsLo']
here = g['wCarrotHere']
g.between_frames(lambda: (g.__setitem__('wPlayerX', g['wCarrotX']), g.__setitem__('wPlayerY', g['wCarrotY'])))
g.tick(3)
check('touching the carrot collects it', here == 1 and g['wCarrotHere'] == 0 and
      g['wCarrotsLo'] == before + 1, (here, g['wCarrotHere'], before, g['wCarrotsLo']))
check('the HUD shows the count', g.m[0x9C00 + 6] == 1 + (g['wCarrotsLo'] & 0x0F))
g.go_to(6, 5)
g.go_to(5, 5)
check('a collected carrot stays gone when you come back', g['wCarrotHere'] == 0)
g['wCarrotsHi'], g['wCarrotsLo'] = 0x00, 0x99
g.go_to(7, 5)
g.between_frames(lambda: (g.__setitem__('wPlayerX', g['wCarrotX']), g.__setitem__('wPlayerY', g['wCarrotY'])))
g.tick(3)
check('the count carries in decimal (99 -> 100)',
      (g['wCarrotsHi'], g['wCarrotsLo']) == (0x01, 0x00), (g['wCarrotsHi'], g['wCarrotsLo']))
check('the best count follows a new high', (g['wBestHi'], g['wBestLo']) == (0x01, 0x00),
      (g['wBestHi'], g['wBestLo']))
saved = (g.seed(), g['wRegionX'], g['wRegionY'], g['wCarrotsHi'], g['wCarrotsLo'])
g.stop(save=True)

# ------------------------------------------------------------------ save
g = Game(keep_save=True)
check('a saved world is found on boot', g['wHasSave'] == 1)
check('the title shows the best count', tile_text(g, 0x9800 + 16 * 32 + 6, 9) == text_tiles('BEST 0100'))
g.press('b')
g.tick(5)
now = (g.seed(), g['wRegionX'], g['wRegionY'], g['wCarrotsHi'], g['wCarrotsLo'])
check('the saved world carries on (seed, screen, carrots)', now == saved, (now, saved))
check('the carrot taken before saving is still gone', g['wCarrotHere'] == 0)
g.stop(save=True)

# ------------------------------------------------------------------ new world
g = Game(keep_save=True)
old = g.seed()
g.hold('select', 200)
g.tick(1)
check('a short Select press keeps the world', g.seed() == old and g['wHasSave'] == 1)
g.new_world()
g.tick(2)
check('holding Select makes a new world', g['wHasSave'] == 0 and g.seed() != old)
check('the new seed is shown', tile_text(g, 0x9800 + 15 * 32 + 11, 4) ==
      text_tiles(f'{g.seed():04X}'))
g.press('start')
g.tick(3)
# the seed comes from the clock, so the first carrot can sit right under the
# bunny and be picked up at once: allow that one carrot, and only that way
took = 1 if g['wCarrotHere'] == 0 else 0
check('the new world starts from nothing',
      (g['wRegionX'], g['wRegionY'], g['wCarrotsHi'], g['wCarrotsLo']) == (0, 0, 0, took),
      (g['wRegionX'], g['wRegionY'], g['wCarrotsHi'], g['wCarrotsLo'], g['wCarrotHere']))
check('a new world starts at level 1 with nothing learned',
      g['wLevel'] == 1 and g['wXP'] == 0 and g['wPoints'] == 0 and g['wWeapon'] == 0 and
      not any(g.m[SYMS['wRanks'] + i] for i in range(9)))
check('a new world keeps the best count', (g['wBestHi'], g['wBestLo']) == (0x01, 0x00))

# ------------------------------------------------------------------ an older save
# A save from before the skill tree ("BQ4!") keeps its world and starts the
# growth from level 1, even if old junk sits where the new fields now live.
g.stop(save=True)
ram = old_save(g, b'BQ4!', SYMS['wOldSaveEnd'] - SYMS['wSaveStart'])
ram[4 + 1] = 0x34                      # a seed byte we can spot
open(g.path + '.ram', 'wb').write(bytes(ram))
g = Game(keep_save=True)
check('an older save is still found', g['wHasSave'] == 1 and g['wSeedLo'] == 0x34, (g['wHasSave'], g['wSeedLo']))
check('an older save starts at level 1 with nothing learned',
      g['wLevel'] == 1 and g['wPoints'] == 0 and g['wWeapon'] == 0 and
      not any(g.m[SYMS['wRanks'] + i] for i in range(9)), (g['wLevel'], g['wPoints']))
g.press('b')
g.tick(5)
g.stop(save=True)
check('saving again writes the new format', open(g.path + '.ram', 'rb').read()[:4] == b'BQ7!')
g = Game(keep_save=True)
g.press('start')
g.tick(3)

# ------------------------------------------------------------------ toddler test
rnd = random.Random(99)
ok = True
buttons = ['a', 'b', 'start', 'select', 'up', 'down', 'left', 'right']
for i in range(3000):
    if i % 7 == 0:
        for btn in buttons:
            g.pb.button_release(btn)
        for btn in rnd.sample(buttons, rnd.randrange(0, 4)):
            g.pb.button_press(btn)
    g.tick()
    pc = g.pb.register_file.PC
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] not in (1, 2, 3, 4) \
            or (g['wGameState'] == 1 and g['wScrollDir'] == 0 and not feet_clear(g)):
        ok = False
        break
check('3000 frames of button mashing: no crash, never stuck in a wall', ok, i)

music_moves = set()
for _ in range(120):
    g.tick()
    music_moves.add(g['wMusPos'])
check('the music plays', len(music_moves) > 8)
g.pb.screen.image.save(os.path.join(TMP, 'last.png'))
g.stop(save=False)

# ------------------------------------------------------------------ modes
import art  # noqa: E402

OAM = SYMS['ShadowOAM']
CR_WANDER, CR_HAPPY, CR_WARN, CR_LEAP, CR_REST, CR_DIZZY, CR_FOLLOW = 1, 2, 3, 4, 5, 6, 7
FIELDS = ('x', 'y', 'state', 'timer', 'dir', 'sx', 'sy', 'face', 'hp', 'flash')


def crit(g, i):
    base = SYMS['wCritters'] + i * 10
    return {f: g.m[base + n] for n, f in enumerate(FIELDS)}


def set_crit(g, i, **kw):
    base = SYMS['wCritters'] + i * 10
    for f, v in kw.items():
        g.m[base + FIELDS.index(f)] = v & 0xFF


def crit_feet_clear(g, c):
    cells = g.cells()
    x, y = c['x'], c['y']
    if x > 144 or y > 112:
        return False
    for fx, fy in ((x + 3, y + 6), (x + 12, y + 6), (x + 3, y + 15), (x + 12, y + 15)):
        if cells[(fy >> 4) * 10 + (fx >> 4)] >= 2:
            return False
    return True


def carrots(g):
    return int(f"{g['wCarrotsHi']:02X}{g['wCarrotsLo']:02X}")


def set_carrots(g, n):
    d = f'{n:04d}'
    g['wCarrotsHi'], g['wCarrotsLo'] = int(d[:2], 16), int(d[2:], 16)


g = Game()
check('a new game starts in Cuddle mode', g['wMode'] == 0)
check('the title shows both modes',
      tile_text(g, 0x9800 + 11 * 32 + 2, 6) == text_tiles('CUDDLE') and
      tile_text(g, 0x9800 + 11 * 32 + 10, 9) == text_tiles('ADVENTURE'))
check('the title shows the two pictures',
      tile_text(g, 0x9800 + 8 * 32 + 4, 2) == [art.BG_HEART, art.BG_HEART + 1] and
      tile_text(g, 0x9800 + 8 * 32 + 14, 2) == [art.BG_STAR, art.BG_STAR + 1])
check('the arrow points at the heart', g.m[OAM + 57] == 44 and g.m[OAM + 58] == art.SPR_ARROW)
check('the title shows the Adventure bunny under the star',
      tile_text(g, 0x9800 + 12 * 32 + 10, 9) == text_tiles('LV01 WAND'))
check('the title bunny stands by the heart', g['wTitleX'] == 52)
g.press('right')
g.tick(2)
check('Right picks Adventure', g['wMode'] == 1 and g.m[OAM + 57] == 124)
check('the title bunny sets off toward the star', 52 < g['wTitleX'] < 92)
g.tick(60)
check('the title bunny hops over to the star', g['wTitleX'] == 92)
g.press('left')
g.tick(2)
check('Left picks Cuddle again', g['wMode'] == 0 and g.m[OAM + 57] == 44)
g.press('right')
g.press('start')
g.tick(3)
check('the title arrow goes away in play', g.m[OAM + 56] == 0)
g.tick(8)                       # the first screen saves once its block of the world maze is made
g.stop(save=True)
g = Game(keep_save=True)
check('the mode is saved with the world', g['wMode'] == 1 and g.m[OAM + 57] == 124)
g.press('left')
g.press('start')
g.tick(3)

# ------------------------------------------------------------------ critters (Cuddle)
ok, bad, peeks = True, None, 0
for _ in range(40):
    s, x, y = random.randrange(65536), random.randrange(256), random.randrange(256)
    g.set_seed(s)
    g.go_to(x, y)
    _, cells, _ = worldref.region(s, x, y)
    want = worldref.critters(s, x, y, cells)
    hiding = worldref.peek(s, x, y, cells)
    want += [hiding] if hiding is not None else []
    peeks += hiding is not None
    got = [g.m[SYMS['wCritCell'] + i] for i in range(g['wCritCount'])]
    if got != want or g['wPeekHere'] != (hiding is not None):
        ok, bad = False, (hex(s), x, y, got, want)
        break
check('critters start where the reference says, peekaboo ones too (40 screens)', ok and peeks, bad)

# peekaboo: hiding behind a bush until the bunny comes up
rnd = random.Random(51)
CR_PEEK = 8
while True:
    s, x, y = rnd.randrange(1, 65536), rnd.randrange(256), rnd.randrange(1, 256)
    _, cells, _ = worldref.region(s, x, y)
    hiding = worldref.peek(s, x, y, cells)
    if hiding is not None and cells[hiding - 10] == 0:
        break
g.set_seed(s)
g.go_to(x, y)
k = g['wCritCount'] - 1


def far_away():
    g['wPlayerX'], g['wPlayerY'] = (hiding % 10 * 16 + 80) % 144, 112 if hiding < 40 else 0


g.between_frames(far_away)
g.tick(40)
c = crit(g, k)
check('Cuddle: a hiding critter is behind its bush, ears over the top',
      c['state'] == CR_PEEK and (c['x'], c['y'] + 11) == (hiding % 10 * 16, hiding // 10 * 16) and
      g.m[0xFE00 + (24, 32, 120)[k] + 3] & 0x80, (c, hiding))
g.pb.screen.image.save(os.path.join(TMP, 'peek.png'))
g.between_frames(lambda: (g.__setitem__('wPlayerX', c['x']), g.__setitem__('wPlayerY', max(0, c['y'] - 5))))
g.tick(3)
check('Cuddle: walk up and it pops out giggling', crit(g, k)['state'] == CR_HAPPY and
      not g.m[0xFE00 + (24, 32, 120)[k] + 3] & 0x80, crit(g, k))
g.tick(60)
check('Cuddle: ... and follows the bunny', crit(g, k)['state'] == CR_FOLLOW, crit(g, k))
rnd = random.Random(52)
n = sum(worldref.peek(s, x, y, worldref.region(s, x, y)[1]) is not None
        for s, x, y in ((rnd.randrange(1, 65536), rnd.randrange(256), rnd.randrange(256)) for _ in range(3000)))
check('about 1 Cuddle screen in 6 has a peekaboo critter', 400 < n < 600, n)

# singing flowers
while True:
    s, x, y = rnd.randrange(1, 65536), rnd.randrange(256), rnd.randrange(256)
    b, cells, _ = worldref.region(s, x, y)
    drawn = worldref.draw_cells(s, x, y, cells)
    if 1 in drawn and any(cells[i] == drawn[i] == 0 for i in range(80)):
        break
g.set_seed(s)
g.go_to(x, y)


def hop_on(cell):
    def put():
        g['wCritCount'] = 0
        g['wPlayerX'], g['wPlayerY'] = cell % 10 * 16, cell // 10 * 16
        g['wHop'], g['wCarrotHere'] = 0, 0
    g.between_frames(put)
    at = g['wSingPos']
    g.press('a')
    g.tick(20)
    note = g.m[SYMS['wSingSfx'] + 3] | g.m[SYMS['wSingSfx'] + 4] << 8
    return at, g['wSingPos'], note


tune = worldref.melody(s, b)
heard, flower = [], drawn.index(1)
for _ in range(12):
    was_at, now_at, note = hop_on(flower)
    nxt = (was_at + 1) % 32
    while tune[nxt] == worldref.REST:
        nxt = (nxt + 1) % 32
    heard.append(now_at == nxt and note == worldref.note_freq(tune[nxt]))
check('Cuddle: hopping on a flower sings the next note of the tune (12 hops)', all(heard), heard)
was_at, now_at, _ = hop_on(next(i for i in range(80) if cells[i] == drawn[i] == 0))
check('Cuddle: bare ground does not sing', was_at == now_at)
g.between_frames(lambda: g.__setitem__('wMode', 1))
was_at, now_at, _ = hop_on(flower)
check('Adventure: flowers do not sing', was_at == now_at)
g.between_frames(lambda: g.__setitem__('wMode', 0))

g.set_seed(0x2468)
g.go_to(5, 5)
set_carrots(g, 50)
rnd = random.Random(7)
ok, bad, states = True, None, set()
for i in range(3000):
    if i % 20 == 0:
        for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
            g.pb.button_release(btn)
        g.pb.button_press(rnd.choice(('up', 'down', 'left', 'right')))
        if rnd.random() < 0.3:
            g.pb.button_press(rnd.choice(('a', 'b')))
    g.tick()
    for k in range(g['wCritCount']):
        c = crit(g, k)
        states.add(c['state'])
        if c['state'] != CR_FOLLOW and not (g['wPeekHere'] and k == g['wCritCount'] - 1) and not crit_feet_clear(g, c):   # friends walk where the bunny did
            ok, bad = False, (i, k, c)
    if carrots(g) < 50 or not ok:
        ok, bad = False, bad or (i, carrots(g))
        break
for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
    g.pb.button_release(btn)
check('Cuddle: critters stay on the screen and out of obstacles', ok, bad)
check('Cuddle: no carrot is ever lost', carrots(g) >= 50, carrots(g))
check('Cuddle: critters never warn or leap', not states & {CR_WARN, CR_LEAP, CR_DIZZY}, states)



def bunny_on_critter():
    g['wCritCount'] = 1
    c = crit(g, 0)
    set_crit(g, 0, state=CR_WANDER, timer=20)
    g['wPlayerX'], g['wPlayerY'] = c['x'], c['y']


g.between_frames(bunny_on_critter)
g.tick(2)
check('Cuddle: a bump makes a critter happy', crit(g, 0)['state'] == CR_HAPPY)
check('Cuddle: a heart floats over it', g.m[OAM + 42] == art.SPR_HEART and 0 < g.m[OAM + 40] < 160)
g.tick(60)
check('Cuddle: then it joins the line behind the bunny', crit(g, 0)['state'] == CR_FOLLOW, crit(g, 0))
g['wHop'] = 0
g.press('b')
check('Cuddle: B hops too', g['wHop'] > 0)
g.tick(6)
check('Cuddle: a friend hops when the bunny does', g.m[0xFE00 + 24] < crit(g, 0)['y'] + 12, (crit(g, 0), g.m[0xFE00 + 24]))
g.tick(20)
g.between_frames(lambda: (g.__setitem__('wPlayerX', 100), g.__setitem__('wPlayerY', 56)))
g.hold('left', 60)
g.tick(20)
c = crit(g, 0)
check('Cuddle: friends follow where the bunny walked',
      c['state'] == CR_FOLLOW and 0 < c['x'] - g['wPlayerX'] < 24 and abs(c['y'] - g['wPlayerY']) < 4,
      (c, g['wPlayerX'], g['wPlayerY']))
g.go_to(g['wRegionX'] + 1, g['wRegionY'])
check('Cuddle: they stay behind on their screen',
      g['wFollowers'] == 0 and all(crit(g, k)['state'] != CR_FOLLOW for k in range(g['wCritCount'])))
check('Cuddle: B never fires', not any(g.m[SYMS['wShots'] + k * 6 + 4] for k in range(6)))
g.press('start')
g.tick(3)
check('Cuddle: Start does not open the skill tree', g['wGameState'] == 1)

# ------------------------------------------------------------------ the world maze (Adventure)
g['wMode'] = 1
rnd = random.Random(21)
bad, walled = [], 0
for _ in range(40):
    s = rnd.randrange(1, 0x10000)
    x, y = rnd.randrange(1, 256), rnd.randrange(256)
    g.set_seed(s)
    g.go_to(x, y)
    b, cells, spot = worldref.region(s, x, y, adventure=True)
    walled += cells != worldref.region(s, x, y)[1]
    if g.cells() != cells or g['wCarrotCell'] != spot or g['wSides'] != worldref.open_sides(s, x, y):
        bad.append((hex(s), x, y))
check('Adventure: 40 screens, walls of the world maze and all, match the reference',
      not bad and walled > 20, (bad[:3], walled))

rnd = random.Random(24)
bad = []
for _ in range(2000):
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(256), rnd.randrange(256)
    a = worldref.open_sides(s, x, y)
    if bool(a & worldref.E_OPEN) != bool(worldref.open_sides(s, x + 1, y) & worldref.W_OPEN) or \
            bool(a & worldref.S_OPEN) != bool(worldref.open_sides(s, x, y + 1) & worldref.N_OPEN):
        bad.append((hex(s), x, y))
check('the world maze: each wall is the same from both sides (2000 screens)', not bad, bad[:3])

bad = []
for _ in range(200):
    s, bx, by = rnd.randrange(1, 0x10000), rnd.randrange(32), rnd.randrange(32)
    m = worldref.block_maze(s, bx, by)
    seen, todo = {0}, [0]
    while todo:
        i = todo.pop()
        for j, ok in ((i + 1, m[i] & 1), (i + 8, m[i] & 2), (i - 1, i & 7 and m[i - 1] & 1),
                      (i - 8, i >= 8 and m[i - 8] & 2)):
            if ok and j not in seen:
                seen.add(j)
                todo.append(j)
    east, south = worldref.block_gaps(s, bx, by)
    if len(seen) != 64 or not east or not south:
        bad.append((hex(s), bx, by, len(seen)))
check('the world maze: every block joins up inside and has a way out east and south (200 blocks)',
      not bad, bad[:3])

rnd = random.Random(25)
n, dead, closed = 3000, 0, 0
for _ in range(n):
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(256), rnd.randrange(256)
    sides = worldref.open_sides(s, x, y)
    dead += worldref.dead_end(s, x, y)
    closed += 4 - bin(sides).count('1')
check('the world maze has dead ends (4-10%) and loops (under 2 walls a screen)',
      0.04 < dead / n < 0.10 and closed / n < 2, (dead / n, closed / n))


def shut_away(cells, sides):
    """Open ground that can't be reached from the middle, or an open side
    with no way out to it."""
    seen, todo = {34}, [34]
    while todo:
        i = todo.pop()
        r, c = divmod(i, 10)
        for j, ok in ((i - 10, r > 0), (i + 10, r < 7), (i - 1, c > 0), (i + 1, c < 9)):
            if ok and j not in seen and cells[j] < 2:
                seen.add(j)
                todo.append(j)
    exits = {worldref.E_OPEN: range(9, 80, 10), worldref.S_OPEN: range(70, 80),
             worldref.W_OPEN: range(0, 80, 10), worldref.N_OPEN: range(10)}
    return any(cells[i] < 2 and i not in seen for i in range(80)) or \
        any(sides & bit and not any(i in seen for i in edge) for bit, edge in exits.items())


rnd = random.Random(22)
bad = []
for _ in range(3000):
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(256), rnd.randrange(256)
    _, cells, spot = worldref.region(s, x, y, adventure=True)
    if shut_away(cells, worldref.open_sides(s, x, y)) or cells[spot] >= 2:
        bad.append((hex(s), x, y))
check('walls never shut anything in, and every open side can be walked out of (3000 screens)', not bad, bad[:3])

# a closed side can't be walked through; an open one can
rnd = random.Random(26)
while True:
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(1, 255), rnd.randrange(256)
    if not worldref.open_sides(s, x, y) & worldref.E_OPEN:
        break
g.set_seed(s)
g.go_to(x, y)
g.between_frames(lambda: (g.__setitem__('wCritCount', 0), g.__setitem__('wPlayerX', 120),
                          g.__setitem__('wPlayerY', 50)))
g.hold('right', 60)
g.tick(4)
check('Adventure: a wall of the world maze can\'t be walked through',
      (g['wRegionX'], g['wRegionY']) == (x, y) and g['wPlayerX'] < 132 and feet_clear(g),
      (g['wRegionX'], g['wPlayerX']))
g.pb.screen.image.save(os.path.join(TMP, 'world-maze-wall.png'))

# coming in from a neighbour at the very top, by a wall: the bunny is put beside it
rnd = random.Random(27)
while True:
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(2, 255), rnd.randrange(256)
    if worldref.open_sides(s, x, y) & worldref.W_OPEN and not worldref.open_sides(s, x, y) & worldref.N_OPEN \
            and worldref.open_sides(s, x - 1, y) & worldref.N_OPEN:
        break
g.set_seed(s)
g.go_to(x - 1, y)
g.between_frames(lambda: (g.__setitem__('wCritCount', 0), g.__setitem__('wPlayerX', 140),
                          g.__setitem__('wPlayerY', 0)))
g.hold('right', 12)
g.settle()
g.tick(4)
check('walking in by a wall\'s corner puts the bunny beside the wall, not in it',
      (g['wRegionX'], g['wRegionY']) == (x, y) and g['wPlayerY'] >= 10 and feet_clear(g),
      (g['wRegionX'], g['wPlayerY']))

# Cuddle has no walls
g.between_frames(lambda: g.__setitem__('wMode', 0))
g.go_to(x + 1, y)
g.go_to(x, y)
check('Cuddle: no walls, every side open', g['wSides'] == 15 and g.cells() == worldref.region(s, x, y)[1])
g.between_frames(lambda: g.__setitem__('wMode', 1))

# a gift that falls over a wall at the end of row 3 lands in the middle
rnd = random.Random(23)
while True:
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(1, 256), rnd.randrange(256)
    if not worldref.open_sides(s, x, y) & worldref.E_OPEN:
        break
g.set_seed(s)
g.go_to(x, y)


def falling():
    g['wCritCount'] = 0
    g['wPlayerX'], g['wPlayerY'] = 72, 112
    g['wBalState'], g['wBalTimer'] = 2, 1
    g['wBalX'], g['wBalY'] = 9 * 16 + 4, 2


g.between_frames(falling)
g.tick(2)
landed = g.cells()[((g['wBalY'] + 10) // 16) * 10 + (g['wBalX'] + 4) // 16]
check('a gift falling onto a wall lands on open ground',
      g['wBalState'] == 3 and landed < 2, (hex(s), x, y, g['wBalX'], g['wBalY'], landed))

# the map draws the walls
rnd = random.Random(28)
while True:
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(1, 256), rnd.randrange(256)
    if (worldref.open_sides(s, x, y) & 3) == 0:
        break
g.set_seed(s)
g.go_to(x, y)
g.open_map()
g.tick(3)
here = 0x9800 + (1 + 2 * 3) * 32 + 1 + 2 * 4
colour = worldref.biome_at(s, x, y) % 3
walls = art.MAP_WALLS + 5 * colour
check('the map shows the walls of the world maze',
      g['wGameState'] == 2 and tile_text(g, here + 1, 1) == [walls] and
      tile_text(g, here + 32, 2) == [walls + 1, walls + 4], (tile_text(g, here, 2), tile_text(g, here + 32, 2)))
g.pb.screen.image.save(os.path.join(TMP, 'map-walls.png'))
g.press('a')
g.tick(5)
g.go_to(0, 0)                   # home: the garden's tiles are in use
g.open_map()
g.tick(3)
g.press('a')
g.tick(5)
check('back from the map at home, the garden\'s tiles are put back', all(
    g.m[0x8000 + art.MAP_WALLS * 16 + k] == art.tile_bytes()[art.MAP_WALLS * 16 + k] for k in range(15 * 16)))

# ------------------------------------------------------------------ critters (Adventure)
g.set_seed(0x1357)
g.go_to(9, 9)
check('Adventure: critters wait a moment when the bunny walks in',
      all(crit(g, k)['state'] == CR_REST for k in range(g['wCritCount'])))

rnd = random.Random(11)
ok, bad = True, None
prev = [crit(g, k) for k in range(2)]
warn_run = [0, 0]
leaps = hits = 0
blink_was = 0
for i in range(5000):
    if i % 15 == 0:
        for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
            g.pb.button_release(btn)
        g.pb.button_press(rnd.choice(('up', 'down', 'left', 'right')))
        if rnd.random() < 0.15:
            g.pb.button_press(rnd.choice(('a', 'b')))
    g.tick()
    if g['wBlink'] > blink_was:
        hits += 1
    blink_was = g['wBlink']
    now = [crit(g, k) for k in range(2)]
    for k in range(g['wCritCount']):
        if now[k]['state'] == CR_WARN:
            warn_run[k] += 1
        if now[k]['state'] == CR_LEAP and prev[k]['state'] != CR_LEAP:
            leaps += 1
            if prev[k]['state'] != CR_WARN or warn_run[k] < 30:
                ok, bad = False, ('leap without warning', i, k, prev[k], warn_run[k])
        if now[k]['state'] != CR_WARN:
            warn_run[k] = 0
        if not crit_feet_clear(g, now[k]):
            ok, bad = False, ('in a wall', i, k, now[k])
    prev = now
    if not ok:
        break
for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
    g.pb.button_release(btn)
check('Adventure: every leap comes after a warning', ok and leaps > 0, (bad, leaps))
check('Adventure: critters stay out of obstacles', ok, bad)

# a leap that lands on the bunny
g.tick(130)


def leap_onto_bunny():
    g['wCritCount'] = 1
    c = crit(g, 0)
    set_carrots(g, 5)
    g['wHop'], g['wBlink'], g['wDropHere'] = 0, 0, 0
    g['wPlayerX'], g['wPlayerY'] = c['x'], c['y']
    set_crit(g, 0, state=CR_LEAP, timer=8, sx=0, sy=0, face=0)


g.between_frames(leap_onto_bunny)
g.tick(2)
check('Adventure: a leap that lands bumps the bunny', g['wBlink'] > 0 and g['wKnock'] > 0)
check('Adventure: the bump drops one carrot', carrots(g) == 4 and g['wDropHere'] == 1, carrots(g))
g.tick(2)
check('the HUD shows the lower count', tile_text(g, 0x9C00 + 3, 4) == text_tiles('0004'))
check('the critter rests after a hit', crit(g, 0)['state'] == CR_REST)
g.tick(70)
g.between_frames(lambda: (g.__setitem__('wPlayerX', g['wDropX']), g.__setitem__('wPlayerY', g['wDropY'])))
g.tick(2)
check('Adventure: the dropped carrot can be picked up again', carrots(g) == 5 and g['wDropHere'] == 0)



def leap_while_hopping():
    set_crit(g, 0, state=CR_LEAP, timer=8, sx=0, sy=0)
    g['wPlayerX'], g['wPlayerY'] = crit(g, 0)['x'], crit(g, 0)['y']
    g['wHop'] = 12


g.between_frames(leap_while_hopping)
g.tick(2)
check('Adventure: hopping over a leap is safe', carrots(g) == 5 and g['wBlink'] == 0)

g.tick(20)


def leap_with_no_carrots():
    set_carrots(g, 0)
    set_crit(g, 0, state=CR_LEAP, timer=8, sx=0, sy=0)
    g['wPlayerX'], g['wPlayerY'] = crit(g, 0)['x'], crit(g, 0)['y']
    g['wHop'] = 0


g.between_frames(leap_with_no_carrots)
g.tick(2)
check('Adventure: with no carrots a bump drops nothing', carrots(g) == 0 and g['wDropHere'] == 0)

g.tick(70)


def critter_in_front():
    g['wCritCount'] = 1
    g['wTier'] = 0
    # on the middle row, which is always open ground
    set_crit(g, 0, x=88, y=56, state=CR_REST, timer=200, hp=2, flash=0)
    g['wPlayerX'], g['wPlayerY'] = 48, 56
    g['wAim'], g['wFacing'], g['wHop'], g['wFireCD'], g['wKnock'] = 0, 0, 0, 0, 0
    g['wLevel'], g['wXP'], g['wPoints'], g['wWeapon'] = 1, 0, 0, 0
    for i in range(9):          # the button mashing above may have earned a skill
        g.m[SYMS['wRanks'] + i] = 0
    for i in range(6 * 6):
        g.m[SYMS['wShots'] + i] = 0


g.between_frames(critter_in_front)
g.press('b', 2)
check('Adventure: B fires a shot the way the bunny faces',
      any(g.m[SYMS['wShots'] + k * 6 + 4] for k in range(6)) and g['wHop'] == 0,
      ([g.m[SYMS['wShots'] + k] for k in range(36)], g['wHop'], g['wKnock'], g['wFireCD'], g['wGameState']))
g.hold('b', 40)
check('Adventure: shots calm a critter down (a heart, no more leaping)',
      crit(g, 0)['hp'] == 0 and crit(g, 0)['state'] in (CR_HAPPY, CR_REST, CR_WANDER, CR_FOLLOW), crit(g, 0))
check('Adventure: calming one gives stars', g['wXP'] == 1, g['wXP'])


def one_hp_left():
    critter_in_front()
    set_crit(g, 0, hp=1)
    g['wFollowers'], g['wTrailHead'] = 0, 0     # the bunny was moved by hand: a fresh trail
    for i in range(64):
        g.m[SYMS['wTrail'] + 2 * i], g.m[SYMS['wTrail'] + 2 * i + 1] = 48, 56


g.between_frames(one_hp_left)
burst = squish = False
for _ in range(40):
    g.hold('b', 1)
    burst |= g['wBurstT'] > 0 and g.m[OAM + 24 * 4 + 2] == art.SPR_STAR
    squish |= g.m[OAM + 24 + 2] == art.SPR_CRITTER + 8
    if crit(g, 0)['hp'] == 0 and burst and squish:
        break
check('Adventure: calming one bursts into stars', burst, g['wBurstT'])
check('Adventure: a calmed critter squishes flat for a moment', squish)
g.tick(60)
check('Adventure: a calmed critter joins the line behind the bunny', crit(g, 0)['state'] == CR_FOLLOW, crit(g, 0))
g.hold('left', 40)       # along the middle row, which is always open
g.tick(30)
c = crit(g, 0)
check('Adventure: friends in the line follow where the bunny walked',
      c['state'] == CR_FOLLOW and c['x'] < 44 and c['x'] > g['wPlayerX'] and abs(c['y'] - g['wPlayerY']) < 4,
      (c, g['wPlayerX'], g['wPlayerY']))
g.press('a')
check('Adventure: A hops', g['wHop'] > 0)

# ------------------------------------------------------------------ the skill tree
SK = {n: i for i, (n, _, _) in enumerate(balance.SKILLS)}


def ranks(g):
    return [g.m[SYMS['wRanks'] + i] for i in range(9)]


def set_ranks(g, **kw):
    for name, v in kw.items():
        g.m[SYMS['wRanks'] + SK[name]] = v


def row_has(g, row, s):
    tiles = tile_text(g, 0x9800 + row * 32, 20)
    want = text_tiles(s)
    return any(tiles[i:i + len(want)] == want for i in range(21 - len(want)))


def fresh_bunny():
    g['wCritCount'] = 0
    g['wLevel'], g['wXP'], g['wPoints'], g['wWeapon'] = 1, 0, 0, 0
    for i in range(9):
        g.m[SYMS['wRanks'] + i] = 0
    g['wBubbles'], g['wHop'], g['wBlink'], g['wKnock'] = 0, 0, 0, 0
    g['wPlayerX'], g['wPlayerY'] = 72, 56


g.tick(40)
g.between_frames(fresh_bunny)
region = (g['wRegionX'], g['wRegionY'])
g.press('start')
g.tick(3)
check('Adventure: Start opens the skill tree', g['wGameState'] == 3)
check('the tree shows its three branches',
      tile_text(g, 0x9800 + 3 * 32, 6) == text_tiles('WEAPON') and
      tile_text(g, 0x9800 + 3 * 32 + 7, 5) == text_tiles('GUARD') and
      tile_text(g, 0x9800 + 3 * 32 + 14, 5) == text_tiles('SPEED'))
check('the tree shows a skill name under each branch',
      tile_text(g, 0x9800 + 5 * 32, 4) == text_tiles('PUFF') and
      tile_text(g, 0x9800 + 5 * 32 + 7, 6) == text_tiles('BUBBLE') and
      tile_text(g, 0x9800 + 5 * 32 + 14, 4) == text_tiles('ZOOM'))
check('the WEAPON branch lists three ways to shoot',
      tile_text(g, 0x9800 + 8 * 32, 4) == text_tiles('FIZZ') and
      tile_text(g, 0x9800 + 11 * 32, 5) == text_tiles('ACORN'))
check('the tree says a point is needed first', row_has(g, 15, 'EARN A LEVEL FIRST'))
check('the tree shows a picture by each skill', all(
    g.m[0x9800 + (6 + 3 * (i % 3)) * 32 + 7 * (i // 3)] == art.SKILL_ICONS + i for i in range(9)))
check('the tree shows the level a locked skill opens at',
      tile_text(g, 0x9800 + 9 * 32 + 9, 3) == text_tiles('LV3') and
      tile_text(g, 0x9800 + 12 * 32 + 16, 3) == text_tiles('LV6'))
check('the tree says what the next rank gives', row_has(g, 14, 'NEXT 3 SEEDS'))
g.press('a')
check('the tree: with no points, A learns nothing', ranks(g) == [0] * 9 and g['wPoints'] == 0)
g['wPoints'] = 2     # (the tree screen only reads it on A)
g.press('a')
g.tick(2)
check('the tree: A learns the skill under the cursor',
      ranks(g)[SK['PUFF']] == 1 and g['wPoints'] == 1, (ranks(g), g['wPoints']))
check('the tree draws a full pip for it', g.m[0x9800 + 6 * 32 + 2] == art.PIP_FULL)
check('the next-rank line moves on after learning', row_has(g, 14, 'NEXT 5 SEEDS WIDER'))
check('learning a weapon puts it in use, with a mark by its name',
      g['wWeapon'] == 1 and g.m[0x9800 + 5 * 32 + 5] == art.MARK_TILE, g['wWeapon'])
g.press('down')
g.press('a')
g.tick(2)
check('the tree: every weapon is open from level 1',
      ranks(g)[SK['FIZZ']] == 1 and g['wPoints'] == 0 and g['wWeapon'] == 2, (ranks(g), g['wWeapon']))
check('the mark moves to the new weapon',
      g.m[0x9800 + 8 * 32 + 5] == art.MARK_TILE and g.m[0x9800 + 5 * 32 + 5] == 0)
g.press('up')
g.tick(2)
check('a learnt weapon not in use says A uses it', row_has(g, 15, 'PRESS A TO USE'))
g.press('a')
g.tick(2)
check('A switches back to it for free',
      g['wWeapon'] == 1 and g['wPoints'] == 0 and ranks(g)[SK['PUFF']] == 1, (g['wWeapon'], g['wPoints']))
check('the weapon in use says so', row_has(g, 15, 'IN USE'))
g['wPoints'] = 5
g.press('right')
g.press('down')
g.press('a')
check('the tree: a second-row skill waits for level 3',
      ranks(g)[SK['MEND']] == 0 and g['wPoints'] == 5 and row_has(g, 15, 'LEVEL 3'))
g['wLevel'] = 3
g.press('a')
check('the tree: a skill needs a point in the one above it',
      ranks(g)[SK['MEND']] == 0 and g['wPoints'] == 5)
g.press('up')
for _ in range(4):
    g.press('a')
check('the tree: a skill stops at its top rank (3)',
      ranks(g)[SK['BUBBLE']] == 3 and g['wPoints'] == 2 and row_has(g, 15, 'MASTERED'), ranks(g))
check('the tree: each BUBBLE rank adds a bubble', g['wBubbles'] == 3)
g.press('down')
g.press('a')
check('the tree: at level 3 with a point above, it opens', ranks(g)[SK['MEND']] == 1 and g['wPoints'] == 1)
g.press('b')
g.tick(3)
check('the tree: B goes back to the same screen',
      g['wGameState'] == 1 and (g['wRegionX'], g['wRegionY']) == region and g.m[0xFF40] & 0x80)
check('the HUD shows the level, the weapon and three bubbles',
      tile_text(g, 0x9C00 + 9, 2) == text_tiles('03') and
      tile_text(g, 0x9C00 + 12, 2) == text_tiles('P1') and
      tile_text(g, 0x9C00 + 15, 3) == [art.HUD_BUBBLE] * 3, tile_text(g, 0x9C00 + 9, 8))

# ------------------------------------------------------------------ guard skills


def leap_here(hp=2):
    g['wCritCount'] = 1
    set_carrots(g, 5)
    g['wHop'], g['wBlink'], g['wKnock'], g['wDropHere'] = 0, 0, 0, 0
    g['wPlayerX'], g['wPlayerY'] = 72, 56
    set_crit(g, 0, x=72, y=56, state=CR_LEAP, timer=8, sx=0, sy=0, face=0, hp=hp, flash=0)


g.between_frames(leap_here)
g.tick(2)
check('BUBBLE: a bubble takes the hit and no carrot drops',
      carrots(g) == 5 and g['wBubbles'] == 2 and g['wKnock'] == 0 and g['wDropHere'] == 0,
      (carrots(g), g['wBubbles'], g['wKnock']))
g.tick(80)


def thorny():
    set_ranks(g, BUBBLE=0, THORNS=1)
    g['wBubbles'] = 0
    leap_here(hp=3)


g.between_frames(thorny)
g.tick(2)
check('THORNS: a leaper that lands gets hurt and dizzy',
      crit(g, 0)['hp'] == 3 - balance.THORNS_DAMAGE[1] and crit(g, 0)['state'] == CR_DIZZY and carrots(g) == 4,
      (crit(g, 0), carrots(g)))
g.tick(120)


def mend_setup():
    set_ranks(g, BUBBLE=1, MEND=3, THORNS=0)
    g['wBubbles'] = 1               # full, so the refill timer winds up for MEND 3
    g['wCritCount'] = 0


g.between_frames(mend_setup)
g.tick(2)
g.between_frames(lambda: g.__setitem__('wBubbles', 0))
g.tick(balance.MEND_TIME[3] * 4 - 20)
early = g['wBubbles']
g.tick(30)
check('MEND: an empty bubble fills again, sooner with MEND',
      early == 0 and g['wBubbles'] == 1, (early, g['wBubbles']))

# ------------------------------------------------------------------ speed skills


def zoom_setup(rank):
    def put():
        set_ranks(g, ZOOM=rank)
        g['wPlayerX'], g['wPlayerY'] = 40, 56
        g['wHop'], g['wKnock'] = 0, 0
    return put


g.between_frames(zoom_setup(0))
g.hold('right', 16)
plain = g['wPlayerX'] - 40
g.between_frames(zoom_setup(3))
g.hold('right', 16)
fast = g['wPlayerX'] - 40
check('ZOOM: the bunny walks faster', fast > plain > 0, (plain, fast))
g.between_frames(zoom_setup(0))
g.tick(2)

# ------------------------------------------------------------------ weapons


def gift():
    def put():
        g['wCritCount'] = 0
        g['wPlayerX'], g['wPlayerY'] = 72, 56
        g['wHop'], g['wKnock'] = 0, 0
        g['wLevel'], g['wXP'], g['wTier'] = 1, 0, 2
        g['wBalState'] = 3
        g['wBalX'], g['wBalY'] = 76, 56
    return put


weapon_before = g['wWeapon']
g.between_frames(gift())
g.tick(3)
check('a gift box gives stars', g['wXP'] == balance.GIFT_STARS[2] and g['wBalState'] == 0, g['wXP'])
check('a gift box leaves the weapon alone', g['wWeapon'] == weapon_before)


def arm(weapon, rank):
    def put():
        for k in range(6 * 6):
            g.m[SYMS['wShots'] + k] = 0
        for i in range(3):
            g.m[SYMS['wRanks'] + i] = 0
        if weapon:
            g.m[SYMS['wRanks'] + weapon - 1] = rank
        g['wWeapon'] = weapon
        g['wCritCount'] = 0
        g['wFireCD'], g['wAim'], g['wFacing'], g['wHop'], g['wKnock'] = 0, 0, 0, 0, 0
        g['wPlayerX'], g['wPlayerY'] = 40, 56
        g['wHudDirty'] = 1
    return put


def shots():
    out = []
    for k in range(6):
        base = SYMS['wShots'] + k * 6
        if g.m[base + 4]:
            out.append([g.m[base + i] for i in range(6)])
    return out


def fire(weapon, rank, frames=1):
    g.between_frames(arm(weapon, rank))
    g.press('b', frames)
    return shots()


check('the wand fires one bubble', len(fire(0, 0)) == 1)
check('PUFF 1 fires a burst of three', len(fire(1, 1)) == 3)
check('PUFF 2 fires five', len(fire(1, 2)) == 5)
s1 = fire(1, 1)
g.tick(balance.weapon(1, 1)[1] + 2)
check('a PUFF burst is short', shots() == [], (s1, shots()))
dirs = set()
g.between_frames(arm(2, 3))
for _ in range(6):
    g.hold('b', balance.weapon(2, 3)[0])
    for sh in shots():
        dirs.add((sh[2], sh[3]))
check('FIZZ fires fast, and its bubbles wobble', len(dirs) >= 2, dirs)
g.tick(40)
a1 = fire(3, 1)
check('ACORN fires one fast acorn', len(a1) == 1 and a1[0][5] & 8, a1)
g.tick(19)
far = shots()
check('an acorn flies further than the wand reaches', far and far[0][0] > 48 + 28 * 3, far)
g.tick(40)


def acorn_target():
    arm(3, 1)()
    g['wCritCount'] = 1
    g['wTier'] = 0
    set_crit(g, 0, x=104, y=56, state=CR_REST, timer=200, hp=5, flash=0)


g.between_frames(acorn_target)
g.press('b', 1)
g.tick(20)
check('an acorn calms a lot at once', crit(g, 0)['hp'] == 5 - balance.weapon(3, 1)[2], crit(g, 0))
check('the HUD shows the weapon in use and its rank', tile_text(g, 0x9C00 + 12, 2) == text_tiles('A1'),
      tile_text(g, 0x9C00 + 12, 2))
g.between_frames(arm(0, 0))
g.tick(30)

# ------------------------------------------------------------------ balloons
ok, bad, seen = True, None, 0
g.set_seed(0x5151)
for x in range(20, 32):
    g.go_to(x, 3)
    want = worldref.balloon(0x5151, x, 3)
    st, bx = g['wBalState'], g['wBalX']
    if want is None:
        good = st == 0
    else:
        seen += 1
        good = st == 1 and abs(bx - want[1]) <= 4
    if not good:
        ok, bad = False, (x, want, st, bx)
        break
check('balloons sit where the Python model says', ok and seen > 0, (bad, seen))

# ------------------------------------------------------------------ friends stay friends
g.go_to(12, 9)
fresh = [crit(g, k)['hp'] for k in range(g['wCritCount'])]


def calm_all():
    for k in range(g['wCritCount']):
        set_crit(g, k, hp=0, state=CR_WANDER, timer=10)


g.between_frames(calm_all)
g.tick(3)
check('calming every critter on a screen remembers it', g['wFriendDone'] == 1 and all(fresh))
g.go_to(13, 9)
other = [crit(g, k)['hp'] for k in range(g['wCritCount'])]
g.go_to(12, 9)
back = [crit(g, k) for k in range(g['wCritCount'])]
check('coming back, the calmed critters are still friends',
      all(c['hp'] == 0 and c['state'] in (CR_WANDER, CR_FOLLOW) for c in back) and all(other), (back, other))

rnd = random.Random(5)
ok = True
for i in range(3000):
    if i % 7 == 0:
        for btn in buttons:
            g.pb.button_release(btn)
        for btn in rnd.sample(buttons, rnd.randrange(0, 4)):
            g.pb.button_press(btn)
    g.tick()
    pc = g.pb.register_file.PC
    lo, hi = g['wCarrotsLo'], g['wCarrotsHi']
    bcd = all((v >> 4) < 10 and (v & 15) < 10 for v in (lo, hi))
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] not in (1, 2, 3, 4) or not bcd \
            or (g['wGameState'] == 1 and g['wScrollDir'] == 0 and not feet_clear(g)):
        ok = False
        break
check('Adventure: 3000 frames of button mashing, no crash, count stays sound', ok, i)
g.pb.screen.image.save(os.path.join(TMP, 'adventure.png'))
g.stop(save=False)

# ------------------------------------------------------------------ burrows and rooms below (Adventure)
g = Game()
g.press('right')
g.press('start')
g.tick(10)


def burrow_screens(rnd, n, want=True, giant=False):
    out = []
    while len(out) < n:
        s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(1, 256), rnd.randrange(256)
        if (worldref.burrow(s, x, y) is not None) == want and (not want or worldref.giant(s, x, y) == giant):
            out.append((s, x, y))
    return out


def on_burrow(g):
    return g['wBurrowHere'], g['wBurrowX'], g['wBurrowY']


rnd = random.Random(31)
bad = []
for s, x, y in burrow_screens(rnd, 20) + burrow_screens(rnd, 20, want=False):
    g.set_seed(s)
    g.go_to(x, y)
    c = worldref.burrow(s, x, y)
    want = (0, None, None) if c is None else (1, (c % 10) * 16, (c // 10) * 16)
    got = on_burrow(g)
    if got[0] != want[0] or (c is not None and got != want):
        bad.append((hex(s), x, y, want, got))
check('Adventure: burrows sit where the reference says (40 screens)', not bad, bad[:3])

rnd = random.Random(32)
n = home = not_dead = missing = misplaced = 0
for _ in range(5000):
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(256), rnd.randrange(256)
    c = worldref.burrow(s, x, y)
    if c is None:
        missing += worldref.dead_end(s, x, y) and (x, y) != (0, 0)
        continue
    n += 1
    not_dead += not worldref.dead_end(s, x, y)
    _, cells, spot = worldref.region(s, x, y, adventure=True)
    misplaced += cells[c] >= 2 or not worldref.interior(c) or c == spot
home = sum(worldref.burrow(s, 0, 0) is not None for s in range(1, 400))
check('every dead end of the world maze has a burrow (about 1 screen in 14), never home (5000 screens)',
      250 < n < 500 and home == 0 and not_dead == 0 and missing == 0 and misplaced == 0,
      (n, home, not_dead, missing, misplaced))

s, x, y = burrow_screens(random.Random(33), 1)[0]
g.between_frames(lambda: g.__setitem__('wMode', 0))
g.set_seed(s)
g.go_to(x, y)
check('Cuddle: no burrows', g['wBurrowHere'] == 0)
g.between_frames(lambda: g.__setitem__('wMode', 1))

# the room's walls never shut the bunny away from the treasure or the critters
rnd = random.Random(34)
bad = []
for _ in range(3000):
    s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(256), rnd.randrange(256)
    cells, up, treasure = worldref.room(s, x, y)
    ring = all(cells[i] >= 2 for i in range(80) if not worldref.interior(i))
    seen, todo = {up}, [up]
    while todo:
        i = todo.pop()
        for j in (i - 10, i + 10, i - 1, i + 1):
            if 0 <= j < 80 and j not in seen and cells[j] < 2:
                seen.add(j)
                todo.append(j)
    shut = any(cells[i] < 2 and i not in seen for i in range(80))
    crits = worldref.deep_critters(s, x, y, cells, up)
    near = any(max(abs(c // 10 - up // 10), abs(c % 10 - up % 10)) < 3 for c in crits)
    if not ring or shut or treasure not in seen or near or len(set(crits)) != (1 if worldref.giant(s, x, y) else 3) \
            or any(cells[c] >= 2 for c in crits):
        bad.append((hex(s), x, y))
check('rooms below: walled all round, nothing shut away, critters start 3 blocks from the way up '
      '(3000 rooms)', not bad, bad[:3])


def stand(g, x, y, quiet=True):
    def put():
        if quiet:
            g['wCritCount'] = 0
        g['wPlayerX'], g['wPlayerY'] = x, y
        g['wHop'] = 0
    g.between_frames(put)
    g.tick(2)


def through(g, quiet=True):
    """Stand on the burrow (or the way up) and press A."""
    stand(g, g['wBurrowX'], g['wBurrowY'], quiet)
    g.press('a')
    g.tick(5)
    g.settle()
    g.tick(3)


def bg_pals(g):
    out = []
    for i in range(8, 40, 2):
        g.m[0xFF68] = i
        lo = g.m[0xFF69]
        g.m[0xFF68] = i + 1
        out.append(g.m[0xFF69] << 8 | lo)
    return out


def dim(c):
    return ((c >> 1) & 0x3DEF) + ((c >> 2) & 0x1CE7)


rnd = random.Random(35)
bad = []
for s, x, y in burrow_screens(rnd, 6):
    g.set_seed(s)
    g.go_to(x, y)
    tier, region = g['wTier'], (g['wRegionX'], g['wRegionY'])
    through(g)
    cells, up, treasure = worldref.room(s, x, y)
    want = (1, cells, ((up % 10) * 16, (up // 10) * 16), treasure, worldref.deep_critters(s, x, y, cells, up),
            min(tier + 2, 5), 0, region)
    got = (g['wUnder'], g.cells(), (g['wBurrowX'], g['wBurrowY']), g['wCarrotCell'],
           [g.m[SYMS['wCritCell'] + k] for k in range(g['wCritCount'])], g['wTier'], g['wBalState'],
           (g['wRegionX'], g['wRegionY']))
    if got != want or (g['wPlayerX'], g['wPlayerY']) != got[2]:
        bad.append((hex(s), x, y, [k for k in range(8) if got[k] != want[k]]))
    through(g)
check('A on a burrow goes down to the room the reference says (6 rooms)', not bad, bad[:3])
check('the room: three critters, two tiers tougher, no gift balloon', not bad)

# one room looked at closely
s, x, y = burrow_screens(random.Random(36), 1)[0]
g.set_seed(s)
g.go_to(x, y)
above = bg_pals(g)
check('the burrow is drawn on the screen above', g.m[OAM + 134] == art.SPR_BURROW and
      g.m[OAM + 132] == g['wBurrowY'] + 16, (g.m[OAM + 132], g.m[OAM + 134]))
up_there = (g['wBurrowX'], g['wBurrowY'])
through(g)
g.tick(10)
below = bg_pals(g)
check('the room is the screen\'s own colours, dimmer', below == [dim(c) for c in above] and below != above)
c0, c2 = crit(g, 0), crit(g, 2)
check('the third critter is drawn', g['wCritCount'] == 3 and
      g.m[OAM + 121] - c2['x'] == g.m[OAM + 25] - c0['x'] and g.m[OAM + 120] - c2['y'] == g.m[OAM + 24] - c0['y'],
      (c0, c2, [g.m[OAM + k] for k in (24, 25, 120, 121)]))
check('the treasure and the way up are drawn',
      g.m[OAM + 134] == art.SPR_BURROW and g.m[OAM + 10] == art.SPR_TREASURE and g['wCarrotHere'] == 1,
      [g.m[OAM + k] for k in (8, 9, 10, 134)])
g.pb.screen.image.save(os.path.join(TMP, 'room.png'))

friends, deep = g['wFriendCount'], g['wDeepCount']
g.between_frames(lambda: [set_crit(g, k, hp=0, state=CR_WANDER, timer=10) for k in range(g['wCritCount'])])
g.tick(3)
check('calming the room\'s critters is remembered apart from the screens above',
      g['wFriendDone'] == 1 and g['wDeepCount'] == deep + 1 and g['wFriendCount'] == friends,
      (g['wFriendDone'], deep, g['wDeepCount'], friends, g['wFriendCount']))

through(g)
check('A on the way up comes back up onto the burrow',
      g['wUnder'] == 0 and (g['wPlayerX'], g['wPlayerY']) == up_there and g['wBurrowHere'] == 1,
      (g['wUnder'], g['wPlayerX'], g['wPlayerY'], up_there))
check('above, the colours are back', bg_pals(g) == above)
through(g)
check('going down again, the calmed critters are still friends',
      all(crit(g, k)['hp'] == 0 for k in range(g['wCritCount'])),
      [crit(g, k) for k in range(g['wCritCount'])])

before = (carrots(g), g['wLevel'], g['wXP'])
stand(g, g['wCarrotX'], g['wCarrotY'])
g.tick(3)
after = (carrots(g), g['wLevel'], g['wXP'])
check('the treasure gives 5 carrots and stars', g['wCarrotHere'] == 0 and after[0] == before[0] + 5 and
      after[1:] > before[1:], (before, after))
through(g)
gone = g['wBurrowHere']
g.go_to(x + 1, y)
g.go_to(x, y)
check('once its treasure is taken, the burrow is closed for good', gone == 0 and g['wBurrowHere'] == 0)

# every leap below comes after a warning, and nobody walks into a wall (another room)
s, x, y = burrow_screens(random.Random(39), 1)[0]
g.set_seed(s)
g.go_to(x, y)
through(g)
rnd = random.Random(37)
ok, bad, leaps = True, None, 0
prev = [crit(g, k) for k in range(3)]
warn_run = [0, 0, 0]
for i in range(2000):
    if i % 15 == 0:
        for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
            g.pb.button_release(btn)
        g.pb.button_press(rnd.choice(('up', 'down', 'left', 'right')))
        if rnd.random() < 0.1:
            g.pb.button_press('b')
    g.tick()
    now = [crit(g, k) for k in range(3)]
    for k in range(g['wCritCount']):
        if now[k]['state'] == CR_WARN:
            warn_run[k] += 1
        if now[k]['state'] == CR_LEAP and prev[k]['state'] != CR_LEAP:
            leaps += 1
            if prev[k]['state'] != CR_WARN or warn_run[k] < 30:
                ok, bad = False, ('leap without warning', i, k)
        if now[k]['state'] != CR_WARN:
            warn_run[k] = 0
        if not crit_feet_clear(g, now[k]):
            ok, bad = False, ('critter in a wall', i, k, now[k])
    if not feet_clear(g) or g['wUnder'] != 1 or (g['wRegionX'], g['wRegionY']) != (x & 0xFF, y & 0xFF):
        ok, bad = False, ('bunny', i, g['wUnder'], g['wPlayerX'], g['wPlayerY'])
    prev = now
    if not ok:
        break
for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
    g.pb.button_release(btn)
check('the room: every leap comes after a warning, nobody walks into a wall', ok and leaps > 0, (bad, leaps))

for d in ('right', 'left', 'up', 'down'):
    stand(g, 72, 48)
    g.hold(d, 120)
    g.tick(5)
    if g['wUnder'] != 1 or (g['wRegionX'], g['wRegionY']) != (x & 0xFF, y & 0xFF) or g['wScrollDir']:
        break
check('no edge leads out of a room', g['wUnder'] == 1 and (g['wRegionX'], g['wRegionY']) == (x & 0xFF, y & 0xFF),
      (d, g['wUnder'], g['wRegionX'], g['wRegionY']))
through(g)
check('and the way up still works after all that', g['wUnder'] == 0)


# a game saved below carries on above, on the burrow
s, x, y = burrow_screens(random.Random(38), 1)[0]
g.set_seed(s)
g.go_to(x, y)
up_there = (g['wBurrowX'], g['wBurrowY'])
through(g)
check('a save is made below', g['wUnder'] == 1)
g.stop(save=True)
g = Game(keep_save=True)
g.press('b')
g.tick(5)
check('a game saved below carries on above, on the burrow',
      g['wUnder'] == 0 and (g['wRegionX'], g['wRegionY']) == (x, y) and
      (g['wPlayerX'], g['wPlayerY']) == up_there and g['wBurrowHere'] == 1,
      (g['wUnder'], g['wRegionX'], g['wRegionY'], g['wPlayerX'], g['wPlayerY'], up_there))
g.stop(save=False)

# ------------------------------------------------------------------ the treasure album (Adventure)
def album_flags(g):
    return [g.m[SYMS['wTreasures'] + i] for i in range(9)]


def fur(g, colour=1):
    """The bunny's fur (or, colour 2, ears), plain and in a bubble (sprite palettes 0 and 5)."""
    out = []
    for i in (colour * 2, 5 * 8 + colour * 2):
        g.m[0xFF6A] = i
        lo = g.m[0xFF6B]
        g.m[0xFF6A] = i + 1
        out.append(g.m[0xFF6B] << 8 | lo)
    return out


def all_pals(g):
    out = []
    for i in range(64):
        g.m[0xFF68] = i
        out.append(g.m[0xFF69])
    return out


def open_album(g):
    g.open_map()
    g.tick(10)
    g.press('select')
    g.tick(10)


def album_wrong(g, found):
    """Places in the open album that don't show what they should."""
    bad = []
    for b in range(9):
        addr = 0x9800 + (3 + 4 * (b // 3)) * 32 + 2 + 7 * (b % 3)
        first = art.ALBUM_TILES + 4 * (b if b in found else 9)
        pal = art.ALBUM_LOOK[art.BIOMES[b]][0] if b in found else 0
        at = (addr, addr + 1, addr + 32, addr + 33)
        if [g.m[a] for a in at] != [first + k for k in range(4)] or any(g.m[1, a] != pal for a in at) \
                or tile_text(g, addr + 62, 6) != text_tiles(worldref.ALBUM_NAMES[b]):
            bad.append(art.BIOMES[b])
    return bad


def album_burrows(s):
    """The nearest burrow of each biome in world s: {biome: (screens from home, x, y)}."""
    near = {}
    for y in range(-64, 64):
        for x in range(-64, 64):
            b, d = worldref.biome_at(s, x, y), max(abs(x), abs(y))
            if (b not in near or d < near[b][0]) and worldref.burrow(s, x & 255, y & 255) is not None:
                near[b] = (d, x & 255, y & 255)
    return near


ALBUM_SEED = 0x2468
near = album_burrows(ALBUM_SEED)
check('every biome has a burrow within 64 screens of home', len(near) == 9, near)

g = Game()
g.press('select')
check('Select on the title does not open the album', g['wGameState'] == 0)
g.press('start')                # Cuddle first
g.tick(10)
open_album(g)
check('Cuddle: Select on the map does nothing, there is no album', g['wGameState'] == 2)
g.stop(save=False)

g = Game()
WHITE = [art.PAL_BUNNY[1], art.PAL_BUNNY_BUBBLE[1]]
g.press('right')
g.press('start')
g.tick(10)
g.set_seed(ALBUM_SEED)
g.go_to(*next((x, y) for y in range(1, 60) for x in range(1, 60)
              if all(worldref.borders(ALBUM_SEED, x, y))))     # both border palettes in use
before = all_pals(g)
open_album(g)
check('Adventure: Select on the map opens the album', g['wGameState'] == 4)
check('an empty album shows nine "?" and their biomes', not album_wrong(g, set()), album_wrong(g, set()))
check('the album counts the treasures', tile_text(g, 0x9800 + 32 + 2, 16) == text_tiles('TREASURES 0 OF 9'))
check('no sprites on the album', not any(g.m[OAM + 4 * k] for k in range(40)))
g.press('b')
g.tick(10)
check('any button closes the album, back to the same screen and colours',
      g['wGameState'] == 1 and all_pals(g) == before and not region_on_map(g) and not slots_ok(g))

bad, colours = [], []
for n, b in enumerate(sorted(near)):
    _, x, y = near[b]
    g.go_to(x, y)
    colours.append(fur(g))
    through(g)
    stand(g, g['wCarrotX'], g['wCarrotY'])
    g.tick(3)
    if album_flags(g) != [int(k in sorted(near)[:n + 1]) for k in range(9)] or g['wUnder'] != 1:
        bad.append((art.BIOMES[b], album_flags(g)))
    if n == 4:
        open_album(g)
        some = album_wrong(g, set(sorted(near)[:5]))
        count = tile_text(g, 0x9800 + 32 + 2, 16)
        g.pb.screen.image.save(os.path.join(TMP, 'album-some.png'))
        g.press('a')
        g.tick(10)
        check('the album opened in a room below: five found, four to find',
              not some and count == text_tiles('TREASURES 5 OF 9'), (some, count))
        check('and back to the room', g['wGameState'] == 1 and g['wUnder'] == 1)
    if n < 8:
        through(g)
check('each biome\'s treasure goes into the album when it is taken', not bad, bad)
check('the bunny stays white until the ninth', all(c == WHITE for c in colours), colours)
check('the ninth treasure turns the bunny golden', fur(g) == [art.GOLD_FUR] * 2, fur(g))
g.pb.screen.image.save(os.path.join(TMP, 'golden.png'))
open_album(g)
check('the full album shows all nine', not album_wrong(g, set(range(9))) and
      tile_text(g, 0x9800 + 32 + 1, 18) == text_tiles('ALL NINE TREASURES'), album_wrong(g, set(range(9))))
g.pb.screen.image.save(os.path.join(TMP, 'album-full.png'))
g.press('start')
g.tick(10)
check('Start closes the album without opening the tree', g['wGameState'] == 1)
g.stop(save=True)

g = Game(keep_save=True)
check('the album is saved, and the bunny is golden on the title',
      album_flags(g) == [1] * 9 and fur(g) == [art.GOLD_FUR] * 2, (album_flags(g), fur(g)))
g.pb.screen.image.save(os.path.join(TMP, 'golden-title.png'))
g.new_world()
g.tick(3)
check('a new world empties the album and the bunny is white again',
      album_flags(g) == [0] * 9 and fur(g) == WHITE, (album_flags(g), fur(g)))
g.stop(save=False)

# a save from before the album ("BQ5!") keeps its growth and starts the album empty
ram = old_save(g, b'BQ5!', SYMS['wSave5End'] - SYMS['wSaveStart'])
at = lambda name: 4 + SYMS[name] - SYMS['wSaveStart']      # noqa: E731
ram[at('wLevel')], ram[at('wRanks') + 2], ram[at('wWeapon')] = 7, 2, 3
open(g.path + '.ram', 'wb').write(bytes(ram))
g = Game(keep_save=True)
check('a save from before the album keeps its growth, with an empty album',
      (g['wHasSave'], g.seed(), g['wLevel'], g.m[SYMS['wRanks'] + 2], g['wWeapon']) == (1, ALBUM_SEED, 7, 2, 3)
      and album_flags(g) == [0] * 9 and fur(g) == WHITE,
      (g['wHasSave'], hex(g.seed()), g['wLevel'], g['wWeapon'], album_flags(g)))
g.stop(save=False)

# ------------------------------------------------------------------ three players
SAVED = [n for n in ('wSeedHi', 'wSeedLo', 'wRegionX', 'wRegionY', 'wCarrotsHi', 'wCarrotsLo', 'wMode',
                     'wLevel', 'wXP', 'wWeapon', 'wBestLo', 'wPickedLo')]
SAVE_LEN = SYMS['wSaveEnd'] - SYMS['wSaveStart']


def who(g):
    return tuple(g[n] for n in SAVED) + tuple(album_flags(g))


def pick(g, player):
    while g['wPlayer'] != player:
        g.choose('down')
        g.tick(4)


def pass_game(g):
    """Hold Start on the map: saves, and back to the title."""
    g.open_map()
    g.tick(10)
    g.together(['start'] if g['wMode'] else ['select', 'start'], 125)
    g.tick(30)


def page(ram, n):
    return bytes(ram[n * 256:n * 256 + SAVE_LEN + 6])


def title_right(g):
    """The title shows the picked player's dots, seed, best and level."""
    n = g['wPlayer']
    dots = [g.m[0x9800 + 5 * 32 + 8 + 2 * k] for k in range(3)]
    return (dots == [art.PIP_FULL if k <= n else art.PIP_EMPTY for k in range(3)] and
            tile_text(g, 0x9800 + 15 * 32 + 11, 4) == text_tiles(f'{g.seed():04X}') and
            tile_text(g, 0x9800 + 16 * 32 + 11, 4) == text_tiles(f"{g['wBestHi']:02X}{g['wBestLo']:02X}") and
            tile_text(g, 0x9800 + 12 * 32 + 10, 4) == text_tiles(f"LV{g['wLevel']:02d}") and
            fur(g, 2) == [art.EARS[n]] * 2)


g = Game()
check('a new cartridge starts with player 1', g['wPlayer'] == 0 and title_right(g))
late = []
g.pb.hook_register(0, SYMS['ReadJoypad'], lambda _: late.append(g.m[0xFF44]) if g.m[0xFF44] < 144 else None, None)
seen = []
for btn in ('down', 'down', 'down', 'up', 'up', 'up', 'right', 'down', 'left', 'up'):
    g.press(btn)
    g.tick(4)
    seen.append((g['wPlayer'], title_right(g)))
g.pb.hook_deregister(0, SYMS['ReadJoypad'])
check('Up and Down go round the three players', [p for p, _ in seen] == [1, 2, 0, 2, 1, 0, 0, 1, 1, 0], seen)
check('the title shows each player\'s dots, ears, seed, best and level', all(ok for _, ok in seen), seen)
check('the title is redrawn inside VBlank', not late, late[:5])

# three players with different worlds, modes, levels and albums
made = []
for n, (seed, mode, level, prize) in enumerate(((0x1111, 0, 1, 0), (0x2222, 1, 9, 4), (0x3333, 1, 15, 8))):
    pick(g, n)
    g.press('right' if mode else 'left')
    g.press('a')
    g.tick(10)
    g.set_seed(seed)
    g.between_frames(lambda: (g.__setitem__('wLevel', level), g.__setitem__('wCarrotsLo', 0x10 * (n + 1)),
                              g.m.__setitem__(SYMS['wTreasures'] + prize, 1)))
    g.go_to(10 * (n + 1), 7)
    now = who(g)
    pass_game(g)
    made.append(now)
    check(f'player {n + 1}: holding Start on the map saves and goes to the title, same player',
          g['wGameState'] == 0 and g['wPlayer'] == n and who(g) == now and title_right(g),
          (g['wGameState'], g['wPlayer'], who(g), now))
g.tick(60)
check('Start still held from the map does not start the game', g['wGameState'] == 0)
g.pb.screen.image.save(os.path.join(TMP, 'title-player3.png'))
got = []
for n in range(3):
    pick(g, n)
    got.append(who(g))
check('three players keep three worlds, modes, levels and albums', got == made, (got, made))
pick(g, 1)
g.press('start')
g.tick(10)
g.stop(save=True)
g = Game(keep_save=True)
check('after power-off, the last to play comes first', g['wPlayer'] == 1 and who(g) == made[1])
got = []
for n in range(3):
    pick(g, n)
    got.append(who(g))
check('after power-off, all three are still there', got == made, (got, made))

# either mode, same world
pick(g, 0)
g.choose('right')
g.press('start')
g.tick(10)
pass_game(g)
check('a player can change mode and keep everything', who(g) == tuple(
    1 if name == 'wMode' else v for name, v in zip(SAVED + ['t'] * 9, made[0])), (who(g), made[0]))

# a new world touches nobody else, and nothing until it is played
g.stop(save=True)
was = open(g.path + '.ram', 'rb').read()
g = Game(keep_save=True)
pick(g, 2)
old = who(g)
picked = g['wPickedLo']
g.new_world()
g.tick(5)
fresh = g.seed()
check('a new world for player 3 is shown', fresh != 0x3333 and g['wLevel'] == 1 and title_right(g))
g.choose('up')
g.tick(4)
g.choose('down')
g.tick(4)
check('looking at another player before playing it brings the old world back', who(g) == old)
g.new_world()
g.tick(5)
fresh = g.seed()
g.press('start')
g.tick(12)                      # (its first block of the world maze takes 3 frames)
g.stop(save=True)
now = open(g.path + '.ram', 'rb').read()
check('playing the new world saves it for player 3 only',
      all(page(now, n) == page(was, n) and page(now, n + 4) == page(was, n + 4) for n in (0, 1)) and
      now[2 * 256 + 4] << 8 | now[2 * 256 + 5] == fresh, hex(fresh))
check('both copies of each player are the same', all(page(now, n) == page(now, n + 4) for n in range(3)))

# switched off in the middle of a save: the save before it, or the new one
def boot_with(ram):
    open(g.path + '.ram', 'wb').write(bytes(ram))
    return Game(keep_save=True)


was = bytearray(now)
g = boot_with(was)
pick(g, 1)
before = who(g)
g.press('start')
g.tick(10)
g.go_to(77, 88)
after = who(g)
g.stop(save=True)
now = open(g.path + '.ram', 'rb').read()
bad = []
order = [5 * 256 + k for k in range(SAVE_LEN + 6)] + [1 * 256 + k for k in range(SAVE_LEN + 6)]
for cut in (1, 7, 60, SAVE_LEN + 5, SAVE_LEN + 6, SAVE_LEN + 8, SAVE_LEN + 14, 2 * SAVE_LEN + 5):
    ram = bytearray(now)
    for a in order[cut:]:
        ram[a] = was[a]
    g = boot_with(ram)
    pick(g, 1)
    # the first copy is only touched once the second is whole
    if who(g) not in ((before,) if cut < SAVE_LEN + 6 else (before, after) if cut < SAVE_LEN + 14 else (after,)):
        bad.append((cut, who(g)))
    g.stop(save=False)
check('switched off half way through a save (8 places): the last good save loads', before != after and not bad,
      (before, after, bad[:2]))
ram = bytearray(now)
ram[1 * 256 + 20] ^= 0xFF
ram[5 * 256 + 20] ^= 0xFF
g = boot_with(ram)
pick(g, 1)
check('both copies broken: that player starts new, the others are fine',
      g['wHasSave'] == 0 and g['wLevel'] == 1, (g['wHasSave'], g['wLevel']))
pick(g, 0)
check('... and player 1 still loads', g['wHasSave'] == 1 and g.seed() == 0x1111)
g.stop(save=True)

# saves from before there were players: player 1, and only player 1
ram = old_save(g, b'BQ6!', SYMS['wSave6End'] - SYMS['wSaveStart'])
ram[at('wBestHi')], ram[at('wBestLo')] = 0x01, 0x23
ram[at('wTreasures') + 3] = 1
g = boot_with(ram)
got = (g['wPlayer'], g['wHasSave'], g.seed(), g['wPickedHi'], g['wPickedLo'], album_flags(g)[3], g['wDugCount'])
check('a save from before the players becomes player 1', got == (0, 1, 0x1111, 0x01, 0x23, 1, 0), got)
pick(g, 1)
two = g['wHasSave']
pick(g, 2)
check('and players 2 and 3 start new', (two, g['wHasSave']) == (0, 0))
g.press('start')
g.tick(5)
pass_game(g)
pick(g, 0)
check('player 3 playing first leaves the older save alone', g['wHasSave'] == 1 and g.seed() == 0x1111)
g.stop(save=False)

# going to the title and back earns nothing
g = Game()
g.press('right')
g.press('start')
g.tick(10)
s, x, y = burrow_screens(random.Random(36), 1)[0]
g.set_seed(s)
g.go_to(x, y)
g.between_frames(lambda: [set_crit(g, k, hp=0, state=CR_WANDER, timer=10) for k in range(g['wCritCount'])])
g.tick(3)
through(g)
stand(g, g['wCarrotX'], g['wCarrotY'])
g.tick(3)
total = (carrots(g), g['wLevel'], g['wXP'], g['wPickedLo'])
pass_game(g)
check('passing the game on from a room below works', g['wGameState'] == 0 and
      (g['wRegionX'], g['wRegionY']) == (x & 255, y & 255) and g['wHasSave'] == 1)
pick(g, 1)
g.press('start')
g.tick(10)
pass_game(g)
pick(g, 0)
g.press('start')
g.tick(10)
check('after swapping players a taken treasure is still gone and calmed critters are still friends',
      g['wUnder'] == 0 and g['wBurrowHere'] == 0 and all(crit(g, k)['hp'] == 0 for k in range(g['wCritCount'])) and
      (carrots(g), g['wLevel'], g['wXP'], g['wPickedLo']) == total, (g['wBurrowHere'], total))
g.between_frames(lambda: (g.__setitem__('wDropX', g['wPlayerX']), g.__setitem__('wDropY', g['wPlayerY']),
                          g.__setitem__('wDropHere', 1), g.__setitem__('wBlink', 0)))
g.tick(3)
check('a dropped carrot picked up again is not a new one', carrots(g) == total[0] + 1 and g['wPickedLo'] == total[3],
      (carrots(g), g['wPickedLo'], total))
g.open_map()
g.tick(10)
g.press('start', 30)
g.tick(5)
check('a short Start on the map stays on the map', g['wGameState'] == 2)
g.pb.screen.image.save(os.path.join(TMP, 'map-swap.png'))
g.stop(save=False)

# a toddler on the title and the map: nobody's world is lost
g = boot_with(was)
rnd = random.Random(5)
for i in range(6000):
    if i % 9 == 0:
        for btn in buttons:
            g.pb.button_release(btn)
        for btn in rnd.sample(buttons, rnd.randrange(0, 4)):
            g.pb.button_press(btn)
    if g['wGameState'] == 1 and i % 600 == 0:
        for btn in buttons:
            g.pb.button_release(btn)
        g.tick(2)
        g.settle()
        pass_game(g)
    g.tick()
g.stop(save=True)
now = open(g.path + '.ram', 'rb').read()
check('6000 frames of mashing, title and all: every player keeps their world',
      all(now[n * 256 + 4:n * 256 + 6] == bytes(was[n * 256 + 4:n * 256 + 6]) for n in range(3)))

# ------------------------------------------------------------------ the family garden
check('garden spots are open ground in 3000 worlds, and on the middle rows and columns',
      len(set(worldref.GARDEN_SPOTS)) == 24 and
      all(worldref.region(s, 0, 0, adventure=True)[1][i] < 2 for s in range(1, 3001) for i in worldref.GARDEN_SPOTS))


def set_picked(g, values):
    def put():
        for p, v in enumerate(values):
            d = f'{v:04d}'
            g.m[SYMS['wPickedAll'] + 2 * p], g.m[SYMS['wPickedAll'] + 2 * p + 1] = int(d[:2], 16), int(d[2:], 16)
        d = f"{values[g['wPlayer']]:04d}"
        g['wPickedHi'], g['wPickedLo'] = int(d[:2], 16), int(d[2:], 16)
    g.between_frames(put)


g = Game()
g.press('start')
g.tick(10)
check('a new garden is bare: no flowers, no other decorations', not region_on_map(g) and
      set(worldref.draw_cells(g.seed(), 0, 0, g.cells(), picked_all(g))) <= {0, 2, 3, 4, 5}, region_on_map(g)[:3])
bad = []
for n, picked in enumerate(((9, 0, 0), (10, 25, 39), (70, 140, 230), (240, 299, 9999), (155, 5, 301))):
    g.set_seed(0x2468 + n)
    g.go_to(1, 0)
    set_picked(g, picked)
    g.go_to(0, 0)
    if region_on_map(g) or picked_all(g) != list(picked) or slots_ok(g) or g['wJobLate']:
        bad.append((picked, picked_all(g), region_on_map(g)[:3]))
    if n in (2, 3):
        g.between_frames(lambda: g.__setitem__('wCritCount', 0))
        g.tick(2)
        g.pb.screen.image.save(os.path.join(TMP, f'garden-{n}.png'))
check('the garden grows as the reference says, whoever picked the carrots', not bad, bad[:2])
home_pals = bg_pals(g)
check('at home the flowers have the garden colours', home_pals[5:8] == art.PAL_GARDEN, home_pals[4:8])
g.go_to(1, 0)
want = [c for pal in art.BIOME_PALS[art.BIOMES[g['wBiome']]] for c in pal]
check('leaving home brings the biome\'s own colours back', bg_pals(g) == want and not region_on_map(g))
g.hold('left', 40)
g.settle()
g.stop(save=True)
g = Game(keep_save=True)
pick(g, 1)
g.press('start')
g.tick(10)
got = picked_all(g)
check('after power-off player 2 finds everyone\'s flowers, in their own new world',
      got[0] >= 155 and got[1] == 0 and got[2] == 301 and (g['wRegionX'], g['wRegionY']) == (0, 0) and
      not region_on_map(g), (got, region_on_map(g)[:3]))
g.stop(save=False)

# ------------------------------------------------------------------ burrows on the map (Adventure)
g = Game()
g.press('right')
g.press('start')
g.tick(10)
rnd = random.Random(41)

bad, shown = [], 0
for n in range(8):
    s, x, y = (0x2468, 2, 1) if n == 0 else (rnd.randrange(1, 0x10000), rnd.randrange(256), rnd.randrange(256))
    g.set_seed(s)
    g.go_to(x, y)
    have = [rnd.randrange(2) for _ in range(9)]
    around = [((x + i - 4) & 255, (y + j - 3) & 255, i, j) for j in range(7) for i in range(9)]
    holes = [(a, b, i, j) for a, b, i, j in around if worldref.burrow(s, a, b) is not None]
    dug = holes[:1]

    def put():
        for b in range(9):
            g.m[SYMS['wTreasures'] + b] = have[b]
        g['wDugCount'], g['wDugIdx'] = len(dug), len(dug)
        for a, b, _, _ in dug:
            g.m[SYMS['wDug']], g.m[SYMS['wDug'] + 1] = a, b
    g.between_frames(put)
    g.open_map()
    g.tick(12)
    marks = {(i, j) for j in range(7) for i in range(9)
             if g.m[0x9800 + (1 + 2 * j) * 32 + 1 + 2 * i] in range(art.MAP_BURROW, art.MAP_BURROW + 3)}
    stars = set()
    for _ in range(40):
        g.tick()
        for k in range(4, 21):
            if k != 15 and g.m[0xFE00 + 4 * k]:     # the screen's own sprite table: the shadow is still being filled
                stars.add(((g.m[0xFE00 + 4 * k + 1] - 23) // 16, (g.m[0xFE00 + 4 * k] - 28) // 16))
    open_holes = holes[1:]
    shown += len(open_holes)
    if marks != {(i, j) for _, _, i, j in open_holes} or \
            stars != {(i, j) for a, b, i, j in open_holes if not have[worldref.biome_at(s, a, b)]} or \
            (g['wRegionX'], g['wRegionY']) != (x, y):
        bad.append((hex(s), x, y, marks, stars))
    if n == 0:
        g.pb.screen.image.save(os.path.join(TMP, 'map-burrows.png'))
    g.press('b')
    g.tick(10)
check('the map shows open burrows, with stars on treasures the album lacks (8 maps)', not bad and shown > 20,
      (bad[:1], shown))
g.open_map()
g.tick(12)
spots = [(40 + 6 * k, 30 + 8 * k) for k in range(16)]     # a map full of stars, and a crowned bunny


def full_map():
    for k, (py, px) in enumerate(spots):
        g.m[SYMS['wMapMarks'] + 2 * k], g.m[SYMS['wMapMarks'] + 2 * k + 1] = py, px
    g['wMapMarkN'], g['wPartied'] = 16, 0x80


g.between_frames(full_map)
stars = crowned = 0
for _ in range(40):
    g.tick()
    oam = [tuple(g.m[0xFE00 + 4 * k + i] for i in range(4)) for k in range(40)]
    stars = max(stars, len({(o[0], o[1]) for o in oam if o[2] == art.SPR_STAR} & set(spots)))
    crowned |= any(o[0] and o[2] == art.SPR_CROWN for o in oam)
check('a map full of stars keeps all 16 beside the crown', stars == 16 and crowned, (stars, crowned))
g.press('b')
g.tick(10)
g.between_frames(lambda: (g.__setitem__('wMode', 0), g.__setitem__('wPartied', 0)))
g.open_map()
g.tick(12)
check('Cuddle: no burrows on the map', not any(g.m[0x9800 + r * 32 + c] >= art.MAP_BURROW
                                             for r in range(16) for c in range(20)) and g['wMapMarkN'] == 0)
g.stop(save=False)

# ------------------------------------------------------------------ visitors in the garden
CRITTER_TILES = {}
crit_bytes = open(ROM, 'rb').read()[SYMS['CritterTiles']:SYMS['CritterTiles'] + 256 * 9]


def set_guests(g, biomes, first=0):
    def put():
        for b in range(9):
            g.m[SYMS['wGuests'] + b] = int(b in biomes)
        g['wGuestNext'] = first
    g.between_frames(put)


def visitors(g):
    return [g.m[SYMS['wGuestOf'] + k] for k in range(g['wGuestN'])]


def obj_pal(g, n):
    out = []
    for i in range(n * 8, n * 8 + 8, 2):
        g.m[0xFF6A] = i
        lo = g.m[0xFF6B]
        g.m[0xFF6A] = i + 1
        out.append(g.m[0xFF6B] << 8 | lo)
    return out


def visitors_drawn(g):
    """Each visitor has its own biome's tiles and colours."""
    for k, b in enumerate(visitors(g)):
        at = 0x8000 + (art.GUEST_TILES + 8 * k) * 16
        o = 0xFE00 + (24, 32, 120)[k]
        if bytes(g.m[at + i] for i in range(128)) != crit_bytes[256 * b:256 * b + 128] or \
                obj_pal(g, (2, 6, 7)[k]) != art.CRITTER_PALS[art.BIOMES[b]] or \
                not art.GUEST_TILES + 8 * k <= g.m[o + 2] < art.GUEST_TILES + 8 * k + 8 or \
                g.m[o + 3] & 7 != (2, 6, 7)[k]:
            return False
    return True


g = Game()
g.press('start')
g.tick(10)
check('no visitors yet: home has its own critters', g['wGuestN'] == 0 and g['wCritCount'] > 0)
g.go_to(1, 0)
set_guests(g, {1, 3, 4, 6, 8})
seen, ok = [], True
for _ in range(3):
    g.go_to(0, 0)
    g.tick(4)
    seen.append(visitors(g))
    ok &= g['wCritCount'] == 3 and visitors_drawn(g)
    g.go_to(1, 0)
    ok &= g['wGuestN'] == 0
check('three visitors at a time, taking turns', seen == [[1, 3, 4], [6, 8, 1], [3, 4, 6]], seen)
check('each visitor has its own shape and colours', ok)
check('after home the burrow and treasure colours are back',
      obj_pal(g, 7) == art.PAL_BURROW and obj_pal(g, 2) == art.CRITTER_PALS[art.BIOMES[g['wBiome']]])
g.go_to(0, 0)
g.tick(4)
g.pb.screen.image.save(os.path.join(TMP, 'visitors.png'))
g.between_frames(lambda: (g.__setitem__('wPlayerX', crit(g, 2)['x']), g.__setitem__('wPlayerY', crit(g, 2)['y'])))
g.tick(70)
check('Cuddle: a visitor giggles and follows', crit(g, 2)['state'] == CR_FOLLOW, crit(g, 2))
g.between_frames(lambda: g.__setitem__('wMode', 1))
g.go_to(1, 0)
g.go_to(0, 0)
g.tick(4)
check('Adventure: visitors are friends already: no hit points, no stars', g['wCritCount'] == 3 and
      all(crit(g, k)['hp'] == 0 for k in range(3)) and g['wFriendDone'] == 1 and visitors_drawn(g))
set_guests(g, set())
s, x, y = burrow_screens(random.Random(61), 1)[0]
g.set_seed(s)
g.go_to(x, y)
through(g)
here = g['wBiome']
g.between_frames(lambda: [set_crit(g, k, hp=0, state=CR_WANDER, timer=10) for k in range(g['wCritCount'])])
g.tick(3)
check('calming a whole room sends its critter to the garden',
      [g.m[SYMS['wGuests'] + b] & 1 for b in range(9)] == [int(b == here) for b in range(9)])
through(g)
g.stop(save=True)
g = Game(keep_save=True)
pick(g, 2)
g.press('start')
g.tick(10)
check('after power-off it visits every player\'s home', visitors(g) == [here] and visitors_drawn(g), visitors(g))

# ------------------------------------------------------------------ day and night
g.open_map()
g.tick(10)
g.press('b')
g.tick(10)


def flat(pals):
    return [c for p in pals for c in p]


def border_pals(g):
    b = all_pals(g)
    return [[b[8 * p + 2 * i] | b[8 * p + 2 * i + 1] << 8 for i in range(4)] for p in (6, 7)]


def colours_right(g):
    lt = worldref.light(g['wClockHi'] << 8)
    want = [worldref.shade(c, lt) for c in flat(art.BIOME_PALS[art.BIOMES[g['wBiome']]])]
    if (g['wRegionX'], g['wRegionY']) == (0, 0):
        want[5:8] = [worldref.shade(c, lt) for c in art.PAL_GARDEN]
    ok = g['wLight'] == lt and bg_pals(g) == want
    for slot, border in enumerate(worldref.borders(g.seed(), g['wRegionX'], g['wRegionY'])):
        if border:
            ground = art.BIOME_PALS[art.BIOMES[border[1]]][0]
            ok &= border_pals(g)[slot] == [worldref.shade(c, lt) for c in ground]
    return ok and not region_on_map(g) and not slots_ok(g)


def set_clock(g, hi, lo=0xF0):
    def put():
        g['wClockHi'], g['wClockLo'] = hi, lo
    g.between_frames(put)


g.set_seed(SCROLL_SEED)
x, y = next((x, y) for y in range(1, 40) for x in range(1, 40) if all(worldref.borders(SCROLL_SEED, x, y)))
g.go_to(x, y)
g['wJobLate'] = 0
bright = all_pals(g)
seen, ok = [], colours_right(g)
for hi in (worldref.DUSK_AT - 1, worldref.NIGHT_AT - 1, worldref.DAWN_AT - 1, worldref.DAY_LEN - 1):
    set_clock(g, hi)
    g.tick(30)
    seen.append(g['wLight'])
    ok &= colours_right(g)
    if g['wLight'] == 2:
        night = all_pals(g)
        g.pb.screen.image.save(os.path.join(TMP, 'night.png'))
check('dusk, night, dawn and day come round', seen == [1, 2, 1, 0], seen)
check('each recolours the biome and both borders as the reference says', ok)
check('the text, the carrot count and day itself look as before',
      night[:8] == bright[:8] and night[40:48] == bright[40:48] and all_pals(g) == bright)
check('the light changes only during VBlank', g['wJobLate'] == 0)
mid = []
for hi in (worldref.DUSK_AT - 1, worldref.NIGHT_AT - 1):       # the light changes just as the screen scrolls
    for lo in range(0xF4, 0x100, 2):
        g.go_to(5, 5)
        set_clock(g, hi - 1, 0)
        g.go_to(5, 5)

        def at_edge():
            g['wPlayerX'], g['wPlayerY'], g['wKnock'], g['wCritCount'] = 142, 56, 0, 0
            g['wClockHi'], g['wClockLo'] = hi, lo
        g.between_frames(at_edge)
        g.hold('right', 12)
        g.settle()
        g.tick(24)
        mid.append(colours_right(g) and g['wJobLate'] == 0 or (hi, lo, g['wLight'], g['wJobLate'], g['wRegionX'], g['wShadeStep']))
check('a light change while the screen scrolls still ends right (12 times)', all(m is True for m in mid), mid)
ok = True
for i in range(8):
    set_clock(g, worldref.NIGHT_AT + 2, 0)
    g.go_to(rnd.randrange(256), rnd.randrange(256))
    ok &= colours_right(g)
g.go_to(0, 0)
ok &= colours_right(g)
g.open_map()
g.tick(12)
g.press('b')
g.tick(12)
check('at night new screens, home and coming back from the map are dark too', ok and colours_right(g))
g.between_frames(lambda: g.__setitem__('wMode', 1))
g.set_seed(s)
g.go_to(x, y)
s, x, y = burrow_screens(random.Random(62), 1)[0]
g.set_seed(s)
g.go_to(x, y)
through(g)
day = flat(art.BIOME_PALS[art.BIOMES[g['wBiome']]])
check('rooms below keep their own dim at night', g['wLight'] == 2 and bg_pals(g) == [dim(c) for c in day])
through(g)
check('... and it is dark again above', colours_right(g))


def spot_at(d):
    g['wCritCount'] = 1
    set_crit(g, 0, x=88, y=56, state=CR_WANDER, timer=60, hp=2, dir=0, sx=0, sy=0)
    g['wPlayerX'], g['wPlayerY'], g['wHop'], g['wBlink'], g['wKnock'] = 88 - d, 56, 0, 0, 0


g.set_seed(0x1357)
g.go_to(9, 9)
g.between_frames(lambda: spot_at(34))
g.tick(2)
unseen = crit(g, 0)['state']
g.between_frames(lambda: spot_at(24))
g.tick(2)
check('Adventure: at night critters notice from less far away', unseen == CR_WANDER and crit(g, 0)['state'] == 9,   # (a mouse: it runs first)
      (unseen, crit(g, 0)))
g.between_frames(lambda: g.__setitem__('wMode', 0))
g.go_to(8, 9)
set_clock(g, worldref.NIGHT_AT + 2, 0)


def apart():
    g['wCritCount'], g['wPeekHere'] = 1, 0
    set_crit(g, 0, x=88, y=56, state=CR_WANDER, timer=20, hp=0)
    g['wPlayerX'], g['wPlayerY'] = 0, 112


g.between_frames(apart)
zz = still = 0
for _ in range(150):
    g.tick()
    zz += g.m[0xFE00 + 42] == art.SPR_ZZZ and g.m[0xFE00 + 40] > 0
    still += (crit(g, 0)['x'], crit(g, 0)['y']) == (88, 56)
check('Cuddle: at night critters doze', still == 150 and 50 < zz < 110, (still, zz))
g.pb.screen.image.save(os.path.join(TMP, 'doze.png'))
g.between_frames(lambda: (g.__setitem__('wPlayerX', 84), g.__setitem__('wPlayerY', 56)))
g.tick(3)
check('Cuddle: a bump wakes one with a heart', crit(g, 0)['state'] == CR_HAPPY and
      g.m[0xFE00 + 42] == art.SPR_HEART, crit(g, 0))
g.stop(save=False)

# ------------------------------------------------------------------ critter habits (Adventure)
import balance  # noqa: E402

CR_FLEE, CR_SLEEP = 9, 10
MEADOW, BEACH, FOREST, MOUNTAIN, LAKE, VILLAGE, CAVE, DESERT, CASTLE = range(9)
g = Game()
g.press('right')
g.press('start')
g.tick(10)
g.set_seed(0x2468)
SPOT = {}
for y in range(4, 40):
    for x in range(4, 40):
        SPOT.setdefault(worldref.biome_at(0x2468, x, y), (x, y))


def arena(g, biome, dx, dy=0, walls=(), **kw):
    """One critter at (72, 56) on bare ground of this biome, the bunny (dx, dy) from it."""
    if g['wBiome'] != biome:
        g.go_to(*SPOT[biome])

    def put():
        for i in range(80):
            g.m[SYMS['wCells'] + i] = 2 if i in walls else 0
        g['wCritCount'], g['wTier'], g['wBalState'], g['wCarrotHere'], g['wBurrowHere'] = 1, 0, 0, 0, 0
        g['wPlayerX'], g['wPlayerY'] = 72 + dx, 56 + dy
        g['wHop'], g['wBlink'], g['wKnock'], g['wDropHere'], g['wFireCD'] = 0, 0, 0, 0, 0
        g['wWeapon'], g['wFriendDone'] = 0, 0
        for i in range(36):
            g.m[SYMS['wShots'] + i] = 0
        for i in range(9):
            g.m[SYMS['wRanks'] + i] = 0
        rec = dict(x=72, y=56, state=CR_WANDER, timer=0, dir=4, sx=0, sy=0, face=0, hp=5, flash=0)
        rec.update(kw)
        set_crit(g, 0, **rec)
    g.between_frames(put)


def watch(g, frames, until=None):
    out = []
    for _ in range(frames):
        g.tick()
        out.append(crit(g, 0))
        if until and out[-1]['state'] == until:
            break
    return out


def leap_of(biome, dx=30, dy=0):
    """A whole leap from the "!": (warning frames, leap frames, where it went)."""
    arena(g, biome, dx, dy, state=CR_WARN, timer=40)
    g.between_frames(lambda: g.__setitem__('wBlink', 250))     # so a hit does not cut it short
    log = watch(g, 160, CR_REST)
    warn = [c for c in log if c['state'] == CR_WARN]
    leap = [c for c in log if c['state'] == CR_LEAP]
    return len(warn), len(leap), log[-1]['x'] - 72, log[-1]['y'] - 56


leaps = {b: leap_of(b, 0, 30) for b in range(9) if b != BEACH}
check('a leap is 32 pixels, a goat\'s 48, a frog\'s twice 32 (it stops at the edge of the screen)',
      all(v[3] == (48 if b == MOUNTAIN else 56 if b == LAKE else 32) for b, v in leaps.items()), leaps)
crab = leap_of(BEACH, 20, 30)
check('a crab leaps only sideways', crab[2:] == (32, 0), crab)
arena(g, LAKE, 30, state=CR_WARN, timer=2)
dirs = {(c['sx'], c['sy']) for c in watch(g, 60) if c['state'] == CR_LEAP}
check('a frog\'s second leap goes the way of the first', dirs == {(2, 0)}, dirs)
arena(g, BEACH, 72, 56)
log = watch(g, 300)
check('crabs only walk sideways', {c['y'] for c in log} == {56} and len({c['x'] for c in log}) > 10)

arena(g, VILLAGE, 52)
log = watch(g, 200, CR_WARN)
check('a cat creeps closer before it warns', log[-1]['state'] == CR_WARN and 72 + 52 - log[-1]['x'] < 28 and len(log) > 60,
      (len(log), log[-1]))
arena(g, CASTLE, 30)
log = watch(g, 100, CR_WARN)
ran = [c for c in log if c['state'] == CR_FLEE]
check('a mouse runs away, then turns', len(ran) >= 30 and ran[-1]['x'] < 72 - 28 and log[-1]['state'] == CR_WARN and
      log[-1]['face'] == 0, (len(ran), log[-1]))
arena(g, CAVE, 60, walls=(35, 36, 45, 46), state=CR_WANDER, dir=0, timer=60)
over = watch(g, 60)
arena(g, FOREST, 60, walls=(35, 36, 45, 46), state=CR_WANDER, dir=0, timer=60)
stopped = watch(g, 20)
check('bats fly over obstacles, the others do not', max(c['x'] for c in over) > 84 and max(c['x'] for c in stopped) <= 72,
      (over[-1], stopped[-1]))


def shoot(g, biome, dx, dy, **kw):
    """Hit points lost to one shot fired at it from (dx, dy) away."""
    arena(g, biome, dx, dy, **kw)
    aim = (4 if dx > 0 else 0) if dx else (6 if dy > 0 else 2)
    g.between_frames(lambda: (g.__setitem__('wAim', aim), g.__setitem__('wFacing', int(dx > 0))))
    g.press('b', 1)
    g.tick(22)
    return 5 - crit(g, 0)['hp']


calm_dir = dict(state=CR_REST, timer=90)
got = {
    'curled': shoot(g, FOREST, 30, 0, dir=1, **calm_dir), 'rest before a leap': shoot(g, FOREST, 30, 0, dir=0, **calm_dir),
    'uncurled': shoot(g, FOREST, 30, 0, state=CR_REST, timer=31, dir=1),
    'shell': shoot(g, DESERT, 30, 0, state=CR_WARN, timer=60, face=0),
    'shell left': shoot(g, DESERT, -30, 0, state=CR_WARN, timer=60, face=1),
    'behind': shoot(g, DESERT, -30, 0, state=CR_WARN, timer=60, face=0),
    'above': shoot(g, DESERT, 0, -30, state=CR_WARN, timer=60, face=0),
    'tired': shoot(g, DESERT, 30, 0, face=0, dir=1, **calm_dir),
    'cat': shoot(g, VILLAGE, 30, 0, state=CR_WARN, timer=60, face=0)}
check('a curled-up hedgehog and the front of a tortoise\'s shell stop shots, nothing else does',
      got == {k: int(k not in ('curled', 'shell', 'shell left')) for k in got}, got)

rnd = random.Random(71)
bad, leapt = [], set()
for b in range(9):
    g.tick(8)                   # the bunny may just have walked off the last one
    g.settle()
    g.go_to(*SPOT[b])
    was, warned = {}, {}
    for i in range(1500):
        if i % 15 == 0:
            for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
                g.pb.button_release(btn)
            px, py = g['wPlayerX'], g['wPlayerY']
            to = [d for d, ok in (('up', py > 20), ('down', py < 92), ('left', px > 20), ('right', px < 124)) if ok]
            g.pb.button_press(rnd.choice(to))
        g.tick()
        if g['wBiome'] != b:
            break
        for k in range(g['wCritCount']):
            c = crit(g, k)
            if c['state'] == CR_LEAP and was.get(k) != CR_LEAP:
                leapt.add(b)
                if was.get(k) != CR_WARN or warned.get(k, 0) < 30:
                    bad.append((b, i, k, was.get(k), warned.get(k)))
            warned[k] = warned.get(k, 0) + 1 if c['state'] == CR_WARN else 0
            was[k] = c['state']
            if c['x'] > 144 or c['y'] > 112 or (b != CAVE and not crit_feet_clear(g, c)):
                bad.append((b, i, k, c))
for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
    g.pb.button_release(btn)
check('in every biome, every first leap comes after a warning, and nothing gets stuck in a wall',
      not bad and len(leapt) >= 7, (bad[:3], leapt))

# ------------------------------------------------------------------ sleepy giants
rnd = random.Random(72)
picks = burrow_screens(rnd, 6, giant=True)
bad = []
for s, x, y in picks:
    g.set_seed(s)
    g.go_to(x, y)
    tier = g['wTier']
    through(g, quiet=False)
    cells, up, treasure = worldref.room(s, x, y)
    c = crit(g, 0)
    want = (1, cells, up, treasure, 1, 1, (72, 56), balance.GIANT_HP * balance.CRITTER_HP[min(tier + 2, 5)])
    got = (g['wGiant'], g.cells(), g['wBurrowY'] // 16 * 10 + g['wBurrowX'] // 16, g['wCarrotCell'], g['wUnder'],
           g['wCritCount'], (c['x'], c['y']), c['hp'])
    if got != want:
        bad.append((hex(s), x, y, [k for k in range(8) if got[k] != want[k]], c))
    through(g)
    if g['wGiant'] or g['wUnder']:
        bad.append('back up')
check('giants\' rooms are as the reference says: no pillars, one critter, many hit points', not bad, bad[:3])
rnd = random.Random(73)
rooms = [(s, x, y) for s, x, y in ((rnd.randrange(1, 65536), rnd.randrange(256), rnd.randrange(256)) for _ in range(4000))]
check('no giants within 8 screens of home, and 1 room in 3 further out',
      not any(worldref.giant(s, x % 8, y % 8) for s, x, y in rooms) and
      1100 < sum(worldref.giant(s, 8 + x % 120, y) for s, x, y in rooms) < 1550)

s, x, y = picks[0]
g.set_seed(s)
g.go_to(x, y)
through(g, quiet=False)
giant_biome = g['wBiome']
OBJS = (6, 7, 8, 9, 30, 31, 35, 36)
g.tick(30)
c = crit(g, 0)
objs = [tuple(g.m[0xFE00 + 4 * k + j] for j in range(4)) for k in OBJS]
check('the giant is drawn 32x32', {(o[1] - c['x'], o[0] - c['y'] - 8) for o in objs} == {(a, b) for a in (0, 8, 16, 24) for b in (0, 16)}
      and len({o[2] for o in objs}) == 8, objs)


def pixels(g, tile):
    return [[(g.m[0x8000 + tile * 16 + 2 * r] >> (7 - p) & 1) + 2 * (g.m[0x8000 + tile * 16 + 2 * r + 1] >> (7 - p) & 1)
             for p in range(8)] for r in range(8)]


def sheet(g, first, cols, rows):
    """The picture in 8x16-object order: tiles go down each column."""
    out = [[0] * (8 * cols) for _ in range(8 * rows)]
    for t in range(cols * rows):
        for r, row in enumerate(pixels(g, first + t)):
            for p, v in enumerate(row):
                out[t % rows * 8 + r][t // rows * 8 + p] = v
    return out


ok = True
for f in range(3):
    small, big = sheet(g, art.SPR_CRITTER + 4 * f, 2, 2), sheet(g, art.GARDEN_TILES + 16 * f, 4, 4)
    ok &= all(big[r][p] == small[r // 2][p // 2] for r in range(32) for p in range(32))
check('... from the biome\'s own critter, twice the size', ok)
g.pb.screen.image.save(os.path.join(TMP, 'giant.png'))

rnd = random.Random(74)
bad, warned, was, aim, leaps, hits, blink = [], 0, 0, None, 0, 0, 0
for i in range(3000):
    if i % 15 == 0:
        for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
            g.pb.button_release(btn)
        g.pb.button_press(rnd.choice(('up', 'down', 'left', 'right')))
    g.tick()
    c = crit(g, 0)
    if c['state'] == CR_LEAP and was != CR_LEAP:
        leaps += 1
        if was != CR_WARN or warned < 70 or (c['sx'], c['sy']) != aim:
            bad.append((i, was, warned, aim, c))
    if c['state'] == CR_WARN and c['timer'] == balance.GIANT_AIM - 2:
        aim = (c['sx'], c['sy'])
    warned = warned + 1 if c['state'] == CR_WARN else 0
    was = c['state']
    hits += g['wBlink'] > blink
    blink = g['wBlink']
    if not (24 <= c['x'] <= 120 and 24 <= c['y'] <= 88) or not feet_clear(g):
        bad.append((i, c))
for btn in ('up', 'down', 'left', 'right', 'a', 'b'):
    g.pb.button_release(btn)
check('a giant warns long, picks its spot well before it leaps, and stays off the walls', not bad and leaps > 5, (bad[:3], leaps))
check('a giant\'s bump is like any other: the game goes on', hits > 0 and g['wGameState'] == 1, hits)

ribbons = SYMS['wRibbons']


def one_shot_left():
    g['wPlayerX'], g['wPlayerY'], g['wAim'], g['wFacing'] = 24, 60, 0, 0
    g['wHop'], g['wKnock'], g['wFireCD'], g['wBlink'], g['wWeapon'] = 0, 0, 0, 0, 0
    g['wLevel'], g['wXP'], g['wTier'] = 10, 0, 3
    set_crit(g, 0, x=72, y=56, state=CR_REST, timer=200, hp=1, flash=0)


g.between_frames(one_shot_left)
g.hold('b', 40)
c = crit(g, 0)
check('calming a giant leaves a ribbon and four critters\' stars',
      c['hp'] == 0 and g.m[ribbons + giant_biome] == 1 and g['wXP'] == balance.GIANT_STARS * balance.STARS_PER_CALM[3],
      (c, g['wXP'], [g.m[ribbons + b] for b in range(9)]))
g.tick(60)
zz = max(g.m[0xFE00 + 42] == art.SPR_ZZZ and g.m[0xFE00 + 40] > 0 for _ in range(130) if g.tick() or True)
c = crit(g, 0)
check('... and it falls asleep where it is', c['state'] == CR_SLEEP and zz and g['wFollowers'] == 0 and
      objs[0][2] != g.m[0xFE00 + 26], c)
g.pb.screen.image.save(os.path.join(TMP, 'giant-asleep.png'))
g.between_frames(lambda: (g.__setitem__('wDugCount', 0), g.__setitem__('wDugIdx', 0)))  # (its treasure may be taken)
through(g, quiet=False)
through(g, quiet=False)
check('come back and it is still asleep', g['wGiant'] == 1 and crit(g, 0)['state'] == CR_SLEEP and crit(g, 0)['hp'] == 0,
      crit(g, 0))
through(g, quiet=False)
open_album(g)
at = 0x9800 + (3 + 4 * (giant_biome // 3)) * 32 + 4 + 7 * (giant_biome % 3)
check('the album shows the ribbon', [a for a in range(0x9800, 0x9800 + 512) if g.m[a] == art.RIBBON_TILE] == [at])
g.pb.screen.image.save(os.path.join(TMP, 'ribbon.png'))
g.press('b')
g.tick(10)
g.go_to(1, 0)
g.go_to(0, 0)
g.between_frames(lambda: g.__setitem__('wCritCount', 0))
first = art.GARDEN_TILES * 16
rom = open(ROM, 'rb').read()
check('the garden\'s flowers are back at home', bytes(g.m[0x8000 + first + i] for i in range(28 * 16)) ==
      rom[SYMS['TileData'] + first:SYMS['TileData'] + first + 28 * 16])
g.stop(save=True)
g = Game(keep_save=True)
check('ribbons are saved', g.m[ribbons + giant_biome] == 1)
g.stop(save=False)

# ------------------------------------------------------------------ parties at home
g = Game()
g.press('start')
g.tick(10)


def go_home(picked, ribbons=0, partied=None):
    """(party?, bursts seen, celebrated) for a visit home."""
    g.go_to(1, 0)
    away = g['wParty']

    def put():
        d = f'{picked:04d}'
        g['wPickedHi'], g['wPickedLo'] = int(d[:2], 16), int(d[2:], 16)
        if partied is not None:
            g['wPartied'] = partied
        for b in range(9):
            g.m[SYMS['wRibbons'] + b] = int(b < ribbons)
    g.between_frames(put)
    g.go_to(0, 0)
    party, bursts, was = g['wParty'] > 200, 0, 0
    for _ in range(120):
        g.tick()
        bursts += g['wBurstT'] > was
        was = g['wBurstT']
    return party and bursts >= 3 and not away, party or bursts > 0, g['wPartied'] & 0x7F


got = [go_home(29, partied=0), go_home(30), go_home(59), go_home(60), go_home(239), go_home(239), go_home(240), go_home(9999)]
check('a party at home for each new full bloom, and every time once all 8 are out',
      [(a, b) for a, b, _ in got] == [(x, x) for x in (False, True, False, True, True, False, True, True)] and
      [c for _, _, c in got] == [0, 1, 1, 2, 7, 7, 8, 8], got)


def treasures(g, n):
    g.between_frames(lambda: [g.m.__setitem__(SYMS['wTreasures'] + b, int(b < n)) for b in range(9)])


treasures(g, 8)
got = [go_home(0, 0, 0)[1]]
treasures(g, 9)
got += [go_home(0)[0], go_home(0)[0]]
check('... and every time once all nine treasures are', got == [False, True, True], got)


def critters_hop():
    """How high each critter gets off the ground in half a second."""
    high = [0] * g['wCritCount']
    for _ in range(32):
        g.tick()
        for k in range(len(high)):
            high[k] = max(high[k], crit(g, k)['y'] + 16 - g.m[0xFE00 + (24, 32, 120)[k]])
    return high


set_guests(g, {1, 3, 7})        # (none of them hops or flies by itself)
go_home(0)
g.between_frames(lambda: g.__setitem__('wLight', 2))
dancing = critters_hop()
g.tick(420)
g.between_frames(lambda: ([set_crit(g, k, state=CR_WANDER, timer=20, x=64 + 32 * k, y=48) for k in range(3)],
                          g.__setitem__('wPlayerX', 0), g.__setitem__('wPlayerY', 112)))   # nobody gets bumped
calm = critters_hop()
g.between_frames(lambda: g.__setitem__('wLight', 0))
set_guests(g, set())
check('at a party the critters hop, even at night; not after it', len(dancing) == 3 and min(dancing) >= 8 and max(calm) <= 1,
      (dancing, calm))


def crown(g):
    """The crown's place from the bunny's left edge and top, or None."""
    o = 0xFE00 + 60
    if not g.m[o]:
        return None
    return g.m[o + 1] - g.m[0xFE01], g.m[o] - g.m[0xFE00], g.m[o + 2], g.m[o + 3]


treasures(g, 0)
got = [(go_home(239, 0, 0), crown(g))[1], (go_home(240), crown(g))[1]]
check('Cuddle: 8 full blooms are enough for the crown', got[0] is None and got[1] is not None and g['wPartied'] == 0x88, got)
g.between_frames(lambda: (g.__setitem__('wMode', 1), g.__setitem__('wPartied', 0)))
got = []
for blooms, rib, tre in ((239, 9, 9), (240, 8, 9), (240, 9, 8), (240, 9, 9)):
    treasures(g, tre)
    go_home(blooms, rib)
    got.append(crown(g))
check('Adventure: the crown comes with every treasure, ribbon and bloom, and not before',
      got[:3] == [None] * 3 and got[3] is not None and got[3][1:] == (-3, art.SPR_CROWN, 0x13) and g['wPartied'] == 0x88, got)
g.pb.screen.image.save(os.path.join(TMP, 'crown.png'))


def crown_gold():
    """Yellow pixels on the screen where the crown is."""
    x, y = g.m[0xFE00 + 61] - 8, g.m[0xFE00 + 60] - 16
    im = g.pb.screen.image.convert('RGB')
    spot = [im.getpixel((x + i, y + j)) for i in range(8) for j in range(5)]
    return sum(r > 200 and v > 180 and b < 90 for r, v, b in spot)


g.tick(420)                     # the party is over


def crowd(n):
    g.between_frames(lambda: ([set_crit(g, k, state=CR_WANDER, timer=20, dir=4, x=16 + 24 * k, y=56) for k in range(n)],
                              g.__setitem__('wCritCount', n), g.__setitem__('wPlayerX', 96), g.__setitem__('wPlayerY', 56),
                              g.__setitem__('wCarrotHere', 1), g.__setitem__('wCarrotX', 128), g.__setitem__('wCarrotY', 56)))
    g.tick(4)
    return crown_gold()


alone, crowded = crowd(0), crowd(3)
check('the crown still shows in a row with three critters and a carrot', alone >= 5 and crowded == alone, (alone, crowded))
g.between_frames(lambda: g.__setitem__('wMode', 0))
seen = set()
for btn in ('right', 'left'):
    for i in range(40):
        g.hold(btn, 1)
        if i == 5:
            g.press('a')
        c = crown(g)
        seen.add((g.m[0xFE03] >> 5 & 1, g.m[0xFE02] in (art.SPR_BUNNY_B, art.SPR_BUNNY_B + 2)) + (c[:2] if c else (None,)))
check('it sits on the ears both ways, hopping or not', seen == {(0, False, 4, -3), (0, True, 5, -3), (1, False, 5, -3), (1, True, 4, -3)}, seen)
g.open_map()
g.tick(12)
on_map = [crown(g)] + [g.tick() or crown(g) for _ in range(40)]
check('it blinks with the bunny on the map', None in on_map and any(on_map))
g.press('b')
g.tick(12)
treasures(g, 0)
got = go_home(9999, 0)
check('the crown stays when the album is emptied again', crown(g) is not None and g['wPartied'] == 0x88)
g.stop(save=True)
g = Game(keep_save=True)
g.tick(4)
check('it is saved, and worn on the title', crown(g) is not None)
g.choose('down')
g.tick(8)
check('the other players have none', g['wPlayer'] == 1 and crown(g) is None)
g.choose('up')
g.tick(8)
g.new_world()
g.tick(10)
check('a new world keeps the crown', crown(g) is not None and g['wPartied'] == 0x88)
g.press('start')
g.tick(10)
g.between_frames(lambda: g.__setitem__('wPartied', 0))
g.go_to(1, 0)
got = [go_home(0, 8, 0), go_home(0, 9, 0), go_home(0, 9)]
check('... and every time once all nine ribbons are in the album', [a for a, _, _ in got] == [False, True, True] and not got[0][1], got)
g.pb.screen.image.save(os.path.join(TMP, 'party.png'))
g.tick(420)
check('a party ends, and leaves nothing behind', g['wParty'] == 0 and g['wBurstT'] == 0 and not region_on_map(g))
g.between_frames(lambda: g.__setitem__('wMode', 1))
for n, words in ((9, 'ALL NINE RIBBONS'), (3, 'RIBBONS 3 OF 9'), (0, '')):
    g.between_frames(lambda: [g.m.__setitem__(SYMS['wRibbons'] + b, int(b < n)) for b in range(9)])
    open_album(g)
    line = tile_text(g, 0x9800 + 15 * 32, 20)
    first = next((i for i, t in enumerate(line) if t), 0)
    check(f'the album counts {n} ribbons', line[first:first + len(words)] == text_tiles(words) if words else not any(line), line)
    if n == 3:
        g.pb.screen.image.save(os.path.join(TMP, 'ribbons.png'))
    g.press('b')
    g.tick(10)
g.stop(save=False)

# ------------------------------------------------------------------ little hands (Cuddle)
g = Game()
g.press('start')
g.tick(10)
state = lambda: g['wGameState']  # noqa: E731
got = []
for _ in range(20):
    g.press('select', 20)
    g.tick(3)
    got.append(state())
g.press('select', 85)
g.tick(3)
got.append(state())
g.together(['select', 'right'], 200)
got.append(state())
g.press('start', 200)
got.append(state())
check('Cuddle: tapping Select, or holding it with something else, does not open the map', set(got) == {1}, got)
g.pb.button_press('select')
g.tick(100)
check('Cuddle: holding Select alone opens it', state() == 2)
check('... and the map says how to get out', tile_text(g, 0x9800 + 1, 17) == text_tiles('HOLD START+SELECT'))
g.pb.screen.image.save(os.path.join(TMP, 'cuddle-map.png'))
g.tick(560)
early = state()
g.tick(60)
late = state()
g.tick(200)
check('Cuddle: the map closes by itself, and Select must be let go to open it again', (early, late, state()) == (2, 1, 1),
      (early, late, state()))
g.pb.button_release('select')
g.tick(2)
got = []
for btn in ('a', 'b', 'right', 'up'):
    g.open_map()
    g.tick(10)
    on = state()
    g.press(btn)
    g.tick(10)
    got.append((on, state()))
check('Cuddle: any other button goes back to the game', got == [(2, 1)] * 4, got)
g.open_map()
g.tick(10)
got = []
g.press('start', 200)
got.append(state())
g.press('select', 200)
got.append(state())
g.together(['select', 'start'], 100)
got.append(state())
g.together(['select', 'start', 'left'], 200)
got.append(state())
check('Cuddle: one button, a short hold or a handful of buttons does not leave the game', 0 not in got and got[:3] == [2, 2, 2], got)
g.tick(10)
if state() == 1:
    g.open_map()
    g.tick(10)
g.pb.button_press('select')
g.pb.button_press('start')
g.tick(150)
out, seed = state(), g.seed()
g.tick(400)
check('Cuddle: Start and Select together do', out == 0)
check('... and holding on there does not start or make a new world', (state(), g.seed(), g['wHasSave']) == (0, seed, 1))
g.pb.button_release('select')
g.pb.button_release('start')
g.tick(3)
got = []
for btn in ('right', 'up', 'down', 'left') * 5:
    g.press(btn, 40)
    got.append((g['wMode'], g['wPlayer']))
g.together(['right', 'down'], 200)
got.append((g['wMode'], g['wPlayer']))
check('Cuddle title: short or mixed presses keep the player and the mode', set(got) == {(0, 0)}, got)
g.hold('select', 400)
g.tick(3)
check('Cuddle title: Select alone keeps the world', g.seed() == seed and g['wHasSave'] == 1)
g.hold('right', 200)
g.tick(3)
one = g['wMode']
g.press('left')
g.tick(3)
g.hold('down', 100)
g.tick(3)
check('Cuddle title: a second picks the mode or the player', (one, g['wMode'], g['wPlayer']) == (1, 0, 1), (one, g['wMode'], g['wPlayer']))
g.press('up')
g.tick(3)
g.new_world()
g.tick(3)
check('Cuddle title: Select and Start held make a new world', g['wPlayer'] == 0 and g.seed() != seed and g['wHasSave'] == 0)
g.stop(save=False)
g = Game()
g.press('start')
g.tick(10)
rnd, left = random.Random(7), 0
for i in range(1500):
    keys = rnd.sample(['a', 'b', 'start', 'select', 'up', 'down', 'left', 'right'], rnd.randrange(1, 4))
    for k in keys:
        g.pb.button_press(k)
    g.tick(rnd.choice((3, 8, 15, 40)))
    for k in keys:
        g.pb.button_release(k)
    g.tick(1)
    left += state() != 1
check('Cuddle: several minutes of mashing never leaves the game', left == 0 and g['wPlayer'] == 0, left)
g.stop(save=False)

# ------------------------------------------------------------------ the tree's star count
g = Game()
g.press('right')
g.press('start')
g.tick(10)
got = []
for level, xp in ((1, 5), (8, 99), (11, 100), (19, 254)):
    g.between_frames(lambda: (g.__setitem__('wLevel', level), g.__setitem__('wXP', xp)))
    g.press('start')
    g.tick(10)
    got.append(row_has(g, 1, f'STARS {xp:03d} OF {balance.LEVEL_NEED[level]:03d}'))
    g.press('b')
    g.tick(10)
check('the tree counts the stars of every level, three digits long', got == [True] * 4, got)
g.stop(save=False)

# ------------------------------------------------------------------ gifts between players
def gifts(g):
    return [g.m[SYMS['wGuests'] + p] >> 1 for p in range(3)]


g = Game()
g.press('right')
g.press('start')
g.tick(10)
check('no gift to begin with', gifts(g) == [0, 0, 0] and g.m[0xFE00 + 148] == 0)
s, x, y = burrow_screens(random.Random(76), 1)[0]
g.set_seed(s)
g.go_to(x, y)
through(g)
stand(g, g['wCarrotX'], g['wCarrotY'])
g.tick(4)
check('a treasure sends a gift to each of the other two players', gifts(g) == [0, 1, 1], gifts(g))
set_guests(g, {0, 1})
g.between_frames(lambda: [g.m.__setitem__(SYMS['wGuests'] + p, v) for p, v in enumerate((1, 1 | 2 * 7, 2 * 2))])
through(g)
g.between_frames(lambda: (g.__setitem__('wPickedHi', 0), g.__setitem__('wPickedLo', 0x30), g.__setitem__('wPartied', 0)))
g.go_to(0, 0)
g.tick(3)
check('a new full bloom sends one too, up to 7, and visitors are kept',
      gifts(g) == [0, 7, 3] and [g.m[SYMS['wGuests'] + p] & 1 for p in range(3)] == [1, 1, 0] and visitors(g) == [0, 1],
      (gifts(g), visitors(g)))
check('the sender sees no box', g.m[0xFE00 + 148] == 0)
g.go_to(1, 0)
g.go_to(0, 0)
check('the same bloom is not sent twice', gifts(g) == [0, 7, 3], gifts(g))
g.stop(save=True)
g = Game(keep_save=True)
pick(g, 2)
g.press('start')
g.tick(10)
had, ever = carrots(g), picked_all(g)[2]
g.tick(5)
check('after power-off the box waits at home for player 3, in Cuddle too', g['wMode'] == 0 and gifts(g)[2] == 3 and
      g.m[0xFE00 + 150] == art.SPR_CAPSULE and g.m[0xFE00 + 149] == 84)
g.pb.screen.image.save(os.path.join(TMP, 'gift.png'))
g.open_map()
g.tick(12)
check('the box is not on the map', g.m[0xFE00 + 148] == 0)
g.press('b')
g.tick(12)
g.between_frames(lambda: (g.__setitem__('wCritCount', 0), g.__setitem__('wCarrotHere', 0)))
stand(g, 72, 0)
check('walk onto it: 3 carrots a gift, and a party', gifts(g) == [0, 7, 0] and carrots(g) == had + 9 and
      g['wParty'] > 0 and g.m[0xFE00 + 148] == 0, (gifts(g), carrots(g), had, g['wParty']))
g.tick(60)
g.pb.screen.image.save(os.path.join(TMP, 'party.png'))
g.stop(save=True)
g = Game(keep_save=True)
check('an opened gift is gone for good', gifts(g) == [0, 7, 0], gifts(g))
g['wPartied'] = 8
g.new_world()
g.tick(10)
check('a new world does not celebrate old blooms again', g['wPartied'] == 8)
g.stop(save=False)

# ------------------------------------------------------------------ lullabies
g = Game()
g.press('right')
g.press('start')
g.tick(10)
g.go_to(5, 5)


def tempo():
    """Frames from one note to the next, and the melody's volume."""
    at = g['wMusPos']
    while g['wMusPos'] == at:
        g.tick()
    at, n = g['wMusPos'], 0
    while g['wMusPos'] != (at + 4) % 32:
        g.tick()
        n += 1
    return n


day_tune, day_tempo = g.melody(), tempo()
g.between_frames(lambda: (g.__setitem__('wLight', 2), g.__setitem__('wClockHi', worldref.NIGHT_AT + 1)))
g.tick(80)
check('at night the same tune is slower: a lullaby', g.melody() == day_tune and
      tempo() == 4 * (day_tempo // 4 + day_tempo // 8), (day_tempo, tempo()))
g.between_frames(lambda: (g.__setitem__('wLight', 0), g.__setitem__('wClockHi', 0)))
s, x, y = burrow_screens(random.Random(75), 1, giant=True)[0]
g.set_seed(s)
g.go_to(x, y)
through(g, quiet=False)
g.tick(80)
awake = tempo()
g.between_frames(lambda: set_crit(g, 0, state=CR_SLEEP, hp=0))
g.tick(80)
check('and beside a sleeping giant', tempo() == 4 * (awake // 4 + awake // 8), (awake, tempo()))
g.stop(save=False)

# ------------------------------------------------------------------ original Game Boy
g = Game(cgb=False)
check('original Game Boy: the title pictures are intact',
      tile_text(g, 0x9800 + 8 * 32 + 4, 2) == [art.BG_HEART, art.BG_HEART + 1])
g.press('down')
g.tick(4)
g.press('right')
check('original Game Boy: the players\' dots', tile_text(g, 0x9800 + 5 * 32 + 8, 5) ==
      [art.PIP_FULL, 0, art.PIP_FULL, 0, art.PIP_EMPTY])
g.press('start')
g.tick(12)
open_album(g)
row = tile_text(g, 0x9800 + 3 * 32 + 2, 2)
check('original Game Boy: the album is drawn', g['wGameState'] == 4 and
      row == [art.ALBUM_TILES + 36, art.ALBUM_TILES + 37], (g['wGameState'], row))
g.pb.screen.image.save(os.path.join(TMP, 'album-grey.png'))
g.press('b')
g.tick(5)
row = tile_text(g, 0x9800, 20)
check('original Game Boy: the screen is drawn with block tiles', all(t >= 48 for t in row), row)
rnd = random.Random(2)
ok = True
for i in range(1500):
    if i % 10 == 0:
        for btn in buttons:
            g.pb.button_release(btn)
        g.pb.button_press(rnd.choice(buttons[:2] + buttons[4:]))
    g.tick()
    pc = g.pb.register_file.PC
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] not in (1, 2, 3, 4):
        ok = False
        break
for _ in range(3):
    if g['wGameState'] != 1:
        g.press('b')
        g.tick(3)
row = tile_text(g, 0x9800 + 32, 20)
check('original Game Boy: plays in Adventure without trouble', ok and all(t >= 48 for t in row), (i, row))
g.stop(save=False)

print(f'\n{sum(results)}/{len(results)} checks passed')
sys.exit(0 if all(results) else 1)

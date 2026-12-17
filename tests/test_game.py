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
from pyboy import PyBoy  # noqa: E402

ROM = os.path.join(ROOT, 'BunnyQuest.gbc')
SYMS = json.load(open(os.path.join(ROOT, 'BunnyQuest.sym.json')))
TMP = os.environ.get("BQ_SHOTS") or tempfile.mkdtemp(prefix="bunnyquest-")
results = []


def check(name, ok, detail=''):
    results.append(ok)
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
        for _ in range(3):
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
        self.tick(4)                    # the redraw starts a frame or two later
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
    vram_critter = bytes(g.m[0x8000 + art.SPR_CRITTER * 16 + i] for i in range(128))
    if g['wBiome'] != b or vram_blocks != block_bytes[b * 256:(b + 1) * 256] \
            or vram_critter != critter_bytes[b * 128:(b + 1) * 128] or not feet_clear(g):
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
    cells = worldref.draw_cells(seed, g['wRegionX'], g['wRegionY'], g.cells())
    r0, c0 = g['wOrgRow'], g['wOrgCol']
    bad = []
    for r in range(8):
        for c in range(10):
            row, col = (r0 + 2 * r) % 32, (c0 + 2 * c) % 32
            want = art.BLOCK_TILES + cells[r * 10 + c] * 4
            got = [g.m[0x9800 + rr * 32 + cc] for rr, cc in
                   ((row, col), (row, col + 1), (row + 1, col), (row + 1, col + 1))]
            attr = g.m[1, 0x9800 + row * 32 + col]
            pal = cells[r * 10 + c] + (1 if cells[r * 10 + c] < 4 else 2)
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
g.press('select')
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
g.hold('select', 60)
g.tick(1)
check('a short Select press keeps the world', g.seed() == old and g['wHasSave'] == 1)
g.hold('select', 130)
g.tick(2)
check('holding Select makes a new world', g['wHasSave'] == 0 and g.seed() != old)
check('the new seed is shown', tile_text(g, 0x9800 + 15 * 32 + 11, 4) ==
      text_tiles(f'{g.seed():04X}'))
g.press('start')
g.tick(3)
check('the new world starts from nothing',
      (g['wRegionX'], g['wRegionY'], g['wCarrotsHi'], g['wCarrotsLo']) == (0, 0, 0, 0))
check('a new world keeps the best count', (g['wBestHi'], g['wBestLo']) == (0x01, 0x00))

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
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] not in (1, 2) \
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
CR_WANDER, CR_HAPPY, CR_WARN, CR_LEAP, CR_REST, CR_DIZZY = 1, 2, 3, 4, 5, 6
FIELDS = ('x', 'y', 'state', 'timer', 'dir', 'sx', 'sy', 'face')


def crit(g, i):
    base = SYMS['wCritters'] + i * 8
    return {f: g.m[base + n] for n, f in enumerate(FIELDS)}


def set_crit(g, i, **kw):
    base = SYMS['wCritters'] + i * 8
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
g.press('right')
g.tick(2)
check('Right picks Adventure', g['wMode'] == 1 and g.m[OAM + 57] == 124)
g.press('left')
g.tick(2)
check('Left picks Cuddle again', g['wMode'] == 0 and g.m[OAM + 57] == 44)
g.press('right')
g.press('start')
g.tick(3)
check('the title arrow goes away in play', g.m[OAM + 56] == 0)
g.stop(save=True)
g = Game(keep_save=True)
check('the mode is saved with the world', g['wMode'] == 1 and g.m[OAM + 57] == 124)
g.press('left')
g.press('start')
g.tick(3)

# ------------------------------------------------------------------ critters (Cuddle)
ok, bad = True, None
for _ in range(40):
    s, x, y = random.randrange(65536), random.randrange(256), random.randrange(256)
    g.set_seed(s)
    g.go_to(x, y)
    _, cells, _ = worldref.region(s, x, y)
    want = worldref.critters(s, x, y, cells)
    got = [g.m[SYMS['wCritCell'] + i] for i in range(g['wCritCount'])]
    if got != want:
        ok, bad = False, (hex(s), x, y, got, want)
        break
check('critters start where the reference says (40 screens)', ok, bad)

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
        if not crit_feet_clear(g, c):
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
g['wHop'] = 0
g.press('b')
check('Cuddle: B hops too', g['wHop'] > 0)

# ------------------------------------------------------------------ critters (Adventure)
g['wMode'] = 1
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
    g['wHop'], g['wBlink'], g['wDropHere'], g['wBoop'] = 0, 0, 0, 0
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


def wander_next_to_bunny():
    set_crit(g, 0, state=CR_WANDER, timer=30)
    g['wPlayerX'], g['wPlayerY'] = crit(g, 0)['x'], crit(g, 0)['y']
    g['wFacing'], g['wHop'], g['wBoop'] = 0, 0, 0


g.between_frames(wander_next_to_bunny)
g.press('b')
check('Adventure: B boops a critter and it tumbles', crit(g, 0)['state'] == CR_DIZZY)
check('Adventure: B does not hop', g['wHop'] == 0)
check('the tumbling critter is upside down', g.m[OAM + 27] & 0x40 != 0)
g.tick(130)
check('a dizzy critter gets up again', crit(g, 0)['state'] in (CR_WANDER, CR_WARN))
g.press('a')
check('Adventure: A hops', g['wHop'] > 0)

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
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] not in (1, 2) or not bcd \
            or (g['wGameState'] == 1 and g['wScrollDir'] == 0 and not feet_clear(g)):
        ok = False
        break
check('Adventure: 3000 frames of button mashing, no crash, count stays sound', ok, i)
g.pb.screen.image.save(os.path.join(TMP, 'adventure.png'))
g.stop(save=False)

# ------------------------------------------------------------------ original Game Boy
g = Game(cgb=False)
check('original Game Boy: the title pictures are intact',
      tile_text(g, 0x9800 + 8 * 32 + 4, 2) == [art.BG_HEART, art.BG_HEART + 1])
g.press('right')
g.press('start')
g.tick(3)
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
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] not in (1, 2):
        ok = False
        break
row = tile_text(g, 0x9800 + 32, 20)
check('original Game Boy: plays in Adventure without trouble', ok and all(t >= 48 for t in row), (i, row))
g.stop(save=False)

print(f'\n{sum(results)}/{len(results)} checks passed')
sys.exit(0 if all(results) else 1)

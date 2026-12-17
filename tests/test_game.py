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

import worldref  # noqa: E402
from pyboy import PyBoy  # noqa: E402

ROM = os.path.join(ROOT, 'BunnyQuest.gbc')
SYMS = json.load(open(os.path.join(ROOT, 'BunnyQuest.sym.json')))
TMP = tempfile.mkdtemp(prefix='bunnyquest-')
results = []


def check(name, ok, detail=''):
    results.append(ok)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{detail}]'))


class Game:
    """One boot of the game. keep_save=True reuses the battery file."""

    def __init__(self, keep_save=False):
        self.path = os.path.join(TMP, 'BunnyQuest.gbc')
        shutil.copy(ROM, self.path)
        if not keep_save and os.path.exists(self.path + '.ram'):
            os.remove(self.path + '.ram')
        self.pb = PyBoy(self.path, window='null', sound_emulated=False)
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
        self['wSeedHi'], self['wSeedLo'] = seed >> 8, seed & 0xFF
        self['wMusBiome'] = 0xFE        # force the music to be made again

    def cells(self):
        return [self.m[SYMS['wCells'] + i] for i in range(80)]

    def melody(self):
        return [self.m[SYMS['wMelody'] + i] for i in range(32)]

    def go_to(self, x, y):
        """Enter screen (x, y) by walking in from the left edge."""
        self['wRegionX'], self['wRegionY'] = (x - 1) & 0xFF, y & 0xFF
        self['wPlayerX'], self['wPlayerY'] = 144, 56
        self.hold('right', 2)
        self.tick(2)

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

# ------------------------------------------------------------------ edges
g.set_seed(0x1234)
g.go_to(10, 10)
g['wPlayerX'], g['wPlayerY'] = 0, 56
g.hold('left', 3)
g.tick(2)
check('walking off the left edge goes one screen left',
      (g['wRegionX'], g['wPlayerX']) == (9, 144) or (g['wRegionX'] == 9 and g['wPlayerX'] >= 142),
      (g['wRegionX'], g['wPlayerX']))
g['wPlayerX'], g['wPlayerY'] = 72, 0
g.hold('up', 3)
g.tick(2)
check('walking off the top goes one screen up', g['wRegionY'] == 9 and g['wPlayerY'] >= 110,
      (g['wRegionY'], g['wPlayerY']))
g['wPlayerX'], g['wPlayerY'] = 72, 112
g.hold('down', 3)
g.tick(2)
check('walking off the bottom goes one screen down', g['wRegionY'] == 10 and g['wPlayerY'] <= 2,
      (g['wRegionY'], g['wPlayerY']))
g.go_to(0, 0)
g['wPlayerX'] = 0
g.hold('left', 3)
g.tick(2)
check('the world goes on past screen 0', g['wRegionX'] == 255)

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
g['wPlayerX'], g['wPlayerY'] = g['wCarrotX'], g['wCarrotY']
g.tick(2)
check('touching the carrot collects it', here == 1 and g['wCarrotHere'] == 0 and
      g['wCarrotsLo'] == before + 1, (here, g['wCarrotHere'], before, g['wCarrotsLo']))
check('the HUD shows the count', g.m[0x9C00 + 6] == 1 + (g['wCarrotsLo'] & 0x0F))
g.go_to(6, 5)
g.go_to(5, 5)
check('a collected carrot stays gone when you come back', g['wCarrotHere'] == 0)
g['wCarrotsHi'], g['wCarrotsLo'] = 0x00, 0x99
g.go_to(7, 5)
g['wPlayerX'], g['wPlayerY'] = g['wCarrotX'], g['wCarrotY']
g.tick(2)
check('the count carries in decimal (99 -> 100)',
      (g['wCarrotsHi'], g['wCarrotsLo']) == (0x01, 0x00), (g['wCarrotsHi'], g['wCarrotsLo']))
saved = (g.seed(), g['wRegionX'], g['wRegionY'], g['wCarrotsHi'], g['wCarrotsLo'])
g.stop(save=True)

# ------------------------------------------------------------------ save
g = Game(keep_save=True)
check('a saved world is found on boot', g['wHasSave'] == 1)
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
    if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A) or g['wGameState'] != 1 or not feet_clear(g):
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

print(f'\n{sum(results)}/{len(results)} checks passed')
sys.exit(0 if all(results) else 1)

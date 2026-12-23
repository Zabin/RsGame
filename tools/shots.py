#!/usr/bin/env python3
"""Takes the README's pictures (docs/img) from the real ROM in PyBoy.

    python3 tools/build.py && python3 tools/shots.py

Needs: pip install pyboy pillow
Each scene is set up by writing the game's RAM (a grown garden, a full album),
then the game itself draws it. The two moving pictures are played by the bot in
playbot.py.
"""
import os
import random
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import art  # noqa: E402
import playbot  # noqa: E402
import worldref  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.join(playbot.ROOT, 'docs', 'img')
SCALE = 2
SEED = 0x2468
CUDDLE, ADVENTURE = 0, 1
CR_FOLLOW = 7


class Game(playbot.Game):
    """A game being played, in its own temporary folder."""

    def __init__(self, mode, cgb=True):
        self.dir = tempfile.mkdtemp(prefix='bq-shots-')
        path = shutil.copy(playbot.ROM, self.dir)
        self.film = None
        super().__init__(path, cgb=cgb)
        if mode == ADVENTURE:
            self.press('right')
        self.tick(60)
        self.mode = mode

    def play(self, seed=SEED):
        self.press('start')
        self.tick(10)
        self.poke(wSeedHi=seed >> 8, wSeedLo=seed & 0xFF, wMusBiome=0xFE)
        return self

    def tick(self, n=1):
        for _ in range(n):
            super().tick()
            # one frame in 4, but not while the screen is off for a redraw
            if self.film is not None and self.frame % 4 == 0 and self.m[0xFF40] & 0x80:
                self.film.append(self.picture())

    def poke(self, **values):
        """Write variables while the game waits for VBlank."""
        done = []

        def hook(_):
            if not done:
                for name, v in values.items():
                    for i, b in enumerate(v if isinstance(v, (list, bytes)) else [v]):
                        self.m[self.syms[name] + i] = b
                done.append(1)
        self.pb.hook_register(0, self.syms['WaitVBlank'], hook, None)
        while not done:
            self.tick()
        self.pb.hook_deregister(0, self.syms['WaitVBlank'])

    def settle(self):
        for _ in range(120):
            self.tick()
            if self['wScrollDir'] == 0 and self.m[0xFF40] & 0x80:
                break
        self.tick(3)

    def go_to(self, x, y):
        """Walk into screen (x, y) from the left."""
        self.poke(wRegionX=(x - 1) & 255, wRegionY=y & 255, wPlayerX=144, wPlayerY=56)
        self.hold(['right'])
        for _ in range(20):
            self.tick()
            if (self['wRegionX'], self['wRegionY']) == (x & 255, y & 255):
                break
        self.tick(20)
        self.hold([])
        self.settle()

    def down(self):
        """Through the burrow on this screen."""
        self.poke(wCritCount=0, wHop=0, wPlayerX=self['wBurrowX'], wPlayerY=self['wBurrowY'])
        self.tick(2)
        self.press('a')
        self.tick(5)
        self.settle()

    def picture(self):
        im = self.pb.screen.image.convert('RGB')
        return im.resize((160 * SCALE, 144 * SCALE), Image.NEAREST)

    def save(self, name):
        self.picture().quantize(64, dither=Image.Dither.NONE).save(os.path.join(OUT, name + '.png'), optimize=True)

    def stop(self):
        super().stop()
        shutil.rmtree(self.dir)


def save_gif(name, frames):
    """The frames share one palette, so that nothing flickers."""
    sheet = Image.new('RGB', (160, 144 * len(frames[::10])))
    for i, f in enumerate(frames[::10]):
        sheet.paste(f.resize((160, 144), Image.NEAREST), (0, 144 * i))
    pal = sheet.quantize(128, dither=Image.Dither.NONE)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out[0].save(os.path.join(OUT, name + '.gif'), save_all=True, append_images=out[1:],
                duration=70, loop=0, optimize=False)      # 4 frames are 67 ms


def bcd(n):
    return [int(f'{n:04d}'[:2], 16), int(f'{n:04d}'[2:], 16)]


def titles():
    g = Game(CUDDLE)
    g.save('title')
    g.stop()


def find(biome):
    """A screen of this biome with two critters, no border and an open middle."""
    for y in range(1, 60):
        for x in range(2, 60):
            b, cells, _ = worldref.region(SEED, x, y)
            if art.BIOMES[b].lower() == biome and not any(worldref.borders(SEED, x, y)) \
                    and len(worldref.critters(SEED, x, y, cells)) == 2 and sum(c > 1 for c in cells) < 14:
                return x, y


def biomes():
    """The best filled screen of each biome, near home."""
    best = {}
    for y in range(1, 60):
        for x in range(1, 60):
            b, cells, _ = worldref.region(SEED, x, y)
            if any(worldref.borders(SEED, x, y)):
                continue
            n = [cells.count(k) for k in (1, 2, 3)]
            score = min(n[1:]) * 3 + min(n[0], 6) + 4 * len(worldref.critters(SEED, x, y, cells))
            if score > best.get(b, (-1,))[0]:
                best[b] = (score, x, y)
    g = Game(CUDDLE).play()
    for b, (_, x, y) in sorted(best.items()):
        g.poke(wClockHi=0)
        g.go_to(x, y)
        g.save('biome-' + art.BIOMES[b].lower())
    g.stop()


def home():
    """A grown garden with visitors, and the party that comes with the crown."""
    seed = next(s for s in range(1, 999) if worldref.biome_at(s, 0, 0) == [b.lower() for b in art.BIOMES].index('meadow')
                and not any(worldref.borders(s, 0, 0)))
    g = Game(ADVENTURE).play(seed)
    g.go_to(1, 0)
    picked = [240, 170, 120]
    g.poke(wPickedAll=sum((bcd(p) for p in picked), []), wPickedHi=bcd(240)[0], wPickedLo=bcd(240)[1],
           wTreasures=[1] * 9, wRibbons=[1] * 9, wGuests=[1, 1, 0, 0, 1, 0, 0, 0, 0],
           wCarrotsHi=2, wCarrotsLo=0x40, wLevel=12, wFurDirty=1, wPartied=7, wClockHi=0)
    g.go_to(0, 0)
    g.hold(['right'])
    g.tick(24)
    g.hold([])
    while g['wBurstT'] != 5:                # the stars are well apart
        g.tick()
    g.save('party')
    g.stop()


def adventure_screens():
    g = Game(ADVENTURE).play()
    g.go_to(3, 3)
    g.poke(wTreasures=[1, 1, 0, 1, 1, 0, 0, 1, 0], wRibbons=[0, 1, 0, 0, 0, 0, 0, 1, 0],
           wRanks=[2, 3, 0, 2, 1, 0, 1, 0, 0], wWeapon=2, wLevel=11, wPoints=1,
           wCarrotsHi=1, wCarrotsLo=0x28, wBestHi=1, wBestLo=0x28, wHudDirty=1)
    g.press('start')
    g.tick(20)
    g.press('down')
    g.tick(20)
    g.save('tree')
    g.press('b')
    g.tick(20)
    g.press('select')
    g.tick(20)
    while g['wFrame'] & 31 != 8:            # the blinking bunny is showing
        g.tick()
    g.save('map')
    g.press('select')
    g.tick(20)
    g.save('album')
    g.stop()


def below():
    """A room under a burrow with its treasure, and a sleepy giant's room."""
    rnd = random.Random(4)
    want = {False: 'room', True: 'giant'}
    while want:
        s, x, y = rnd.randrange(1, 0x10000), rnd.randrange(9, 30), rnd.randrange(9, 30)
        if worldref.burrow(s, x, y) is None:
            continue
        big = worldref.giant(s, x, y)
        biome = worldref.biome_at(s, x, y)
        if big not in want or art.BIOMES[biome].lower() != {False: 'beach', True: 'lake'}[big]:
            continue
        g = Game(ADVENTURE).play(s)
        g.go_to(x, y)
        g.down()
        g.hold(['left' if g['wPlayerX'] > 72 else 'right'])
        g.tick(16)
        g.hold([])
        g.tick(2)
        g.save(want.pop(big))
        g.stop()


def maze_and_night():
    """A forest screen of the world maze, walled on two sides, entered from the left."""
    g = Game(ADVENTURE).play()
    spots = ((x, y) for x in range(2, 60) for y in range(2, 60) if not any(worldref.borders(SEED, x, y)))
    for x, y in spots:
        sides = worldref.open_sides(SEED, x, y)
        if art.BIOMES[worldref.biome_at(SEED, x, y)].lower() == 'forest' and sides & worldref.W_OPEN \
                and bin(sides).count('1') == 2 and not sides & worldref.S_OPEN:
            break
    g.poke(wClockHi=0)
    g.go_to(x, y)
    g.save('maze')
    g.stop()
    g = Game(CUDDLE).play()
    g.go_to(*find('meadow'))
    g.poke(wClockHi=worldref.NIGHT_AT, wClockLo=0xF0)    # the light changes on the next step
    g.tick(60)
    g.save('night')
    g.stop()


def grey():
    g = Game(CUDDLE, cgb=False).play()
    g.go_to(3, 3)
    g.save('grey')
    g.stop()


def film_adventure():
    """The careful bot calms a few critters."""
    bot = playbot.Bot('careful', SEED, 'fizz')
    g = bot.g = Game(ADVENTURE).play()
    g.poke(wRanks=[0, 2, 0, 1, 0, 0, 1, 0, 0], wWeapon=2, wLevel=5, wClockHi=0)
    g.go_to(6, 4)
    bot.enter_screen()
    g.film = []
    while len(g.film) < 210:
        if g['wGameState'] == 3:
            bot.tree_step()
        elif g['wScrollDir']:
            g.tick()
        else:
            if bot.where() != bot.region:
                bot.enter_screen()
            bot.act()
            g.tick()
    save_gif('adventure', g.film)
    g.stop()


def film_cuddle():
    """Bump each critter, then hop along with them."""
    bot = playbot.Bot('careful', SEED)
    g = bot.g = Game(CUDDLE).play()
    g.go_to(*find('meadow'))
    g.film = []
    corner = 0
    while len(g.film) < 210:
        todo = [c for c in map(g.crit, range(g['wCritCount'])) if c['state'] != CR_FOLLOW]
        if todo:
            keys = bot.steer(todo[0]['x'], todo[0]['y'], 0)
        elif g['wCarrotHere']:
            keys = bot.steer(g['wCarrotX'], g['wCarrotY'], 0)
        else:
            tx, ty = ((124, 56), (72, 56))[corner % 2]
            corner += abs(g['wPlayerX'] - tx) < 5 and abs(g['wPlayerY'] - ty) < 5
            keys = bot.steer(tx, ty, 2)
        g.hold(keys + (['a'] if g.frame % 50 == 0 else []))
        g.tick()
    save_gif('cuddle', g.film)
    g.stop()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    scenes = [titles, biomes, home, adventure_screens, below, maze_and_night, grey, film_adventure, film_cuddle]
    for scene in scenes:
        if len(sys.argv) < 2 or scene.__name__ in sys.argv[1:]:
            scene()
            print('took', scene.__name__)

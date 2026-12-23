#!/usr/bin/env python3
"""Save-state explorer, record and replay, and per-frame checks for Bunny Quest.

The bots in playbot.py play the way a parent might, and the masher plays like a
toddler, but both start from the title every time, so most of what they see is
the first few minutes. The explorer works like Go-Explore (Ecoffet et al.,
Nature 2021): it keeps an archive of *cells* (a coarse summary of the game's
state read from RAM: mode, screen, level band, weapon, underground or not ...),
keeps a PyBoy save state for each, and again and again picks a rarely tried
cell, loads it, and plays a short random burst from there. New cells join the
archive, so play goes further each round without any training.

Every frame, of the explorer and of the bots, goes through CHECKS: rules that
must always hold (the CPU is in ROM, VBlank work ended in time, the carrot count
is sound BCD, the bunny's feet are never in a wall, the level never goes down,
the screen is not blank for seconds while playing ...). A broken rule is saved
as a replay: the buttons held on every frame from power-on (and any RAM the
bot set), which is shrunk by blanking stretches of input while the same rule
still breaks. tests/test_replays.py plays every saved replay.

    python3 tools/explore.py                          # 10 minutes of exploring
    python3 tools/explore.py --minutes 30 --out DIR   # longer, keep the report
    python3 tools/explore.py --replay FILE.json       # play a replay, say what breaks
    python3 tools/explore.py --shrink FILE.json       # make a replay shorter

Needs: pip install pyboy
"""
import argparse
import hashlib
import io
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

# ======================================================================== engine
# (the same in every game's repository; only the ADAPTER part below differs)

BUTTONS = ('a', 'b', 'select', 'start', 'right', 'left', 'up', 'down')
BIT = {b: 1 << i for i, b in enumerate(BUTTONS)}


def mask_of(buttons):
    m = 0
    for b in buttons:
        m |= BIT[b]
    return m


def rle(masks):
    out = []
    for v in masks:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return out


def unrle(pairs):
    out = bytearray()
    for v, n in pairs:
        out += bytes([v]) * n
    return out


def sha1(path):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()


class Machine:
    """One PyBoy boot that records every frame's buttons and every RAM poke, so
    the run can be played again exactly from power-on."""

    def __init__(self, rom, cgb=True):
        from pyboy import PyBoy
        self.tmp = tempfile.mkdtemp(prefix='explore-')
        self.path = os.path.join(self.tmp, os.path.basename(rom))
        shutil.copy(rom, self.path)
        self.pb = PyBoy(self.path, window='null', sound_emulated=False, cgb=cgb)
        self.pb.set_emulation_speed(0)
        self.m = self.pb.memory
        self.mask = 0
        self.masks = bytearray()        # buttons held on each frame
        self.pokes = []                 # [frame, address, value]

    @property
    def frame(self):
        return len(self.masks)

    def set(self, mask):
        if mask == self.mask:
            return
        for b in BUTTONS:
            bit = BIT[b]
            if (self.mask & bit) and not (mask & bit):
                self.pb.button_release(b)
            elif (mask & bit) and not (self.mask & bit):
                self.pb.button_press(b)
        self.mask = mask

    def poke(self, addr, value):
        self.pokes.append([self.frame, addr, value])
        self.m[addr] = value

    def step(self, render=False):
        self.masks.append(self.mask)
        self.pb.tick(1, render)

    @property
    def pc(self):
        return self.pb.register_file.PC

    def snapshot(self):
        f = io.BytesIO()
        self.pb.save_state(f)
        return {'state': zlib.compress(f.getvalue(), 1), 'masks': bytes(self.masks),
                'pokes': [p[:] for p in self.pokes], 'mask': self.mask}

    def restore(self, snap):
        self.pb.load_state(io.BytesIO(zlib.decompress(snap['state'])))
        self.masks = bytearray(snap['masks'])
        self.pokes = [p[:] for p in snap['pokes']]
        # the saved state holds the joypad; release and press to match it
        for b in BUTTONS:
            self.pb.button_release(b)
        want = snap['mask']
        for b in BUTTONS:
            if want & BIT[b]:
                self.pb.button_press(b)
        self.mask = want

    def stop(self):
        self.pb.stop(save=False)
        shutil.rmtree(self.tmp, ignore_errors=True)


def replay(adapter, data, upto=None, checks=True):
    """Play a replay from power-on. Returns (broken rule or None, Machine)."""
    masks = unrle(data['masks'])
    if data.get('rom_sha1') and data['rom_sha1'] != sha1(adapter.ROM):
        print('  (this replay was made on another build; it plays, but may go elsewhere)')
    pokes = {}
    for f, a, v in data.get('pokes', []):
        pokes.setdefault(f, []).append((a, v))
    mc = Machine(adapter.ROM, cgb=data.get('cgb', True))
    ck = adapter.Checks(mc) if checks else None
    end = len(masks) if upto is None else min(upto, len(masks))
    broken = None
    for f in range(end):
        for a, v in pokes.get(f, ()):
            mc.poke(a, v)
        mc.set(masks[f])
        mc.step(render=ck is not None and ck.wants_screen(mc.frame))
        if ck:
            broken = ck.frame()
            if broken:
                break
    return broken, mc


def save_replay(path, adapter, masks, pokes, broken, note=''):
    data = {
        'game': adapter.NAME, 'rom_sha1': sha1(adapter.ROM), 'cgb': True,
        'rule': broken['rule'] if broken else None,
        'detail': broken.get('detail') if broken else None,
        'frame': broken['frame'] if broken else len(masks),
        'status': 'open', 'note': note,
        'masks': rle(masks), 'pokes': pokes,
    }
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    json.dump(data, open(path, 'w'))
    return data


def shrink(adapter, data, budget=60, log=print):
    """Blank stretches of input (ddmin style) while the same rule still breaks.
    Pokes stay as they are (a bot's set-up). Returns the smaller replay."""
    rule = data['rule']
    masks = unrle(data['masks'])[:data['frame'] + 1]
    tries = 0

    def still_breaks(ms):
        nonlocal tries
        tries += 1
        d = dict(data, masks=rle(ms))
        broken, mc = replay(adapter, d)
        mc.stop()
        return broken if broken and broken['rule'] == rule else None

    first = still_breaks(masks)
    if not first:
        log('  shrink: the replay no longer breaks the rule')
        return data
    masks = masks[:first['frame'] + 1]
    chunk = max(1, len(masks) // 2)
    while chunk >= 30 and tries < budget:
        changed = False
        start = 0
        while start < len(masks) and tries < budget:
            seg = masks[start:start + chunk]
            if any(seg):
                trial = masks[:start] + bytes(len(seg)) + masks[start + chunk:]
                b = still_breaks(trial)
                if b:
                    masks = trial[:b['frame'] + 1]
                    changed = True
            start += chunk
        if not changed:
            chunk //= 2
    b = still_breaks(masks)
    pressed = sum(1 for v in masks if v)
    log(f'  shrink: {tries} tries, {len(masks)} frames, buttons down on {pressed}')
    out = dict(data, masks=rle(masks), frame=b['frame'] if b else data['frame'])
    out['shrunk'] = True
    return out


class Broken(Exception):
    pass


class Explorer:
    """Go-Explore with save states: archive of cells, pick, return, explore."""

    def __init__(self, adapter, seed=1, burst=(240, 900), log=print):
        self.ad = adapter
        self.rng = random.Random(seed)
        self.burst = burst
        self.log = log
        self.mc = Machine(adapter.ROM)
        self.checks = adapter.Checks(self.mc)
        self.policy = adapter.Policy(self.rng)
        self.archive = {}               # cell -> {'snap', 'chosen', 'seen', 'found_at'}
        self.broken = []                # replays written
        self.rules_seen = set()
        self.frames = 0
        self.t0 = time.time()
        self.timeline = []

    def add(self, cell):
        a = self.archive.get(cell)
        if a is None:
            self.archive[cell] = {'snap': self.mc.snapshot(), 'chosen': 0, 'seen': 1,
                                  'found_at': round(time.time() - self.t0, 1),
                                  'frame': self.mc.frame}
            return True
        a['seen'] += 1
        # keep the shorter way to reach a cell (a smaller replay if it breaks)
        if self.mc.frame < a['frame'] * 0.7:
            a['snap'], a['frame'] = self.mc.snapshot(), self.mc.frame
        return False

    def pick(self):
        cells = list(self.archive)
        w = [1 / math.sqrt(1 + self.archive[c]['chosen']) + 0.5 / math.sqrt(self.archive[c]['seen'])
             + self.ad.depth(c) for c in cells]
        c = self.rng.choices(cells, w)[0]
        self.archive[c]['chosen'] += 1
        return c

    def after_frame(self, out_dir):
        """Checks and archive after each frame; raises Broken to end the burst."""
        self.frames += 1
        broken = self.checks.frame()
        if broken:
            self.on_broken(broken, out_dir)
            raise Broken()
        if self.mc.frame % 30 == 0:
            c = self.ad.cell(self.mc)
            if c is not None:
                self.add(c)

    def run_burst(self, frames, out_dir):
        self.policy.reset()
        end = self.mc.frame + frames
        try:
            driver = getattr(self.policy, 'drive', None)
            if driver and driver(self, end, out_dir):
                return True
            while self.mc.frame < end:
                self.mc.set(self.policy.next(self.mc))
                self.mc.step(render=self.checks.wants_screen(self.mc.frame))
                self.after_frame(out_dir)
        except Broken:
            return False
        return True

    def on_broken(self, broken, out_dir):
        key = (broken['rule'], broken.get('where'))
        self.log(f"  broke: {broken['rule']} at frame {broken['frame']} ({broken.get('detail')})")
        if key in self.rules_seen:
            return
        self.rules_seen.add(key)
        path = os.path.join(out_dir, f"{self.ad.NAME}-{broken['rule']}-{len(self.broken) + 1}.json")
        save_replay(path, self.ad, bytes(self.mc.masks), self.mc.pokes, broken,
                    note='found by tools/explore.py')
        self.broken.append({'path': path, **broken})

    def run(self, minutes, out_dir):
        self.ad.boot(self.mc)
        self.add(self.ad.cell(self.mc) or ('boot',))
        end = self.t0 + minutes * 60
        rounds = 0
        while time.time() < end:
            cell = self.pick()
            self.mc.restore(self.archive[cell]['snap'])
            self.checks.reset()
            self.run_burst(self.rng.randint(*self.burst), out_dir)
            rounds += 1
            if rounds % 25 == 0:
                el = time.time() - self.t0
                self.timeline.append([round(el), len(self.archive), self.frames])
                self.log(f'  {el / 60:4.1f} min: {len(self.archive)} cells, '
                         f'{self.frames / 3600:.0f} min of play, {len(self.broken)} rules broken')
        return self.report(rounds)

    def report(self, rounds):
        cells = list(self.archive)
        return {
            'game': self.ad.NAME, 'rom_sha1': sha1(self.ad.ROM),
            'minutes_wall': round((time.time() - self.t0) / 60, 1),
            'minutes_played': round(self.frames / 3600, 1), 'bursts': rounds,
            'cells': len(cells), 'coverage': self.ad.coverage(cells),
            'deepest': [list(c) for c in sorted(cells, key=self.ad.depth, reverse=True)[:5]],
            'broken': [{k: v for k, v in b.items()} for b in self.broken],
            'timeline': self.timeline,
        }


def contact_sheet(ex, path, cols=4):
    """A picture of the places the explorer reached: the adapter's showcase()
    picks cells and labels, each is loaded from its save state and shown."""
    from PIL import Image, ImageDraw
    picks = ex.ad.showcase(list(ex.archive))
    shots = []
    mc = ex.mc
    for c, label in picks:
        mc.restore(ex.archive[c]['snap'])
        mc.set(0)
        on = 0
        for k in range(60):             # a screen drawn with the LCD off (the map
            mc.step(render=True)        # makes up to four blocks of the world maze):
            on = on + 1 if mc.m[0xFF40] & 0x80 else 0      # two whole frames with it on
            if k > 1 and on > 2:
                break
        shots.append((mc.pb.screen.image.convert('RGB').resize((320, 288), Image.NEAREST), label))
    if not shots:
        return None
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 330 + 10, rows * 318 + 10), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(shots):
        x, y = 10 + (i % cols) * 330, 10 + (i // cols) * 318
        sheet.paste(im, (x, y))
        d.text((x, y + 291), label, fill=(40, 40, 40))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sheet.save(path)
    return path


def main(adapter):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--minutes', type=float, default=10)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out', default=os.path.join(tempfile.gettempdir(), adapter.NAME + '-explore'))
    ap.add_argument('--replay')
    ap.add_argument('--shrink')
    ap.add_argument('--budget', type=int, default=60, help='replays to spend shrinking')
    ap.add_argument('--no-shrink', action='store_true')
    ap.add_argument('--sheet', help='save a picture of the places reached (PNG)')
    a = ap.parse_args()
    if a.replay:
        data = json.load(open(a.replay))
        broken, mc = replay(adapter, data)
        mc.stop()
        print(f"{a.replay}: {'breaks ' + broken['rule'] + ' at frame ' + str(broken['frame']) if broken else 'plays through, no rule broken'}")
        sys.exit(1 if broken else 0)
    if a.shrink:
        data = json.load(open(a.shrink))
        json.dump(shrink(adapter, data, a.budget), open(a.shrink, 'w'))
        return
    os.makedirs(a.out, exist_ok=True)
    print(f'exploring {adapter.NAME} for {a.minutes} minutes (seed {a.seed}), replays to {a.out}')
    ex = Explorer(adapter, seed=a.seed, burst=getattr(adapter, 'BURST', (240, 900)))
    rep = ex.run(a.minutes, a.out)
    if a.sheet:
        print('sheet:', contact_sheet(ex, a.sheet))
    ex.mc.stop()
    if not a.no_shrink:
        for b in rep['broken']:
            data = json.load(open(b['path']))
            small = shrink(adapter, data, a.budget)
            json.dump(small, open(b['path'], 'w'))
            b['frames_after_shrink'] = small['frame']
    json.dump(rep, open(os.path.join(a.out, 'report.json'), 'w'), indent=1)
    print(json.dumps({k: rep[k] for k in ('cells', 'minutes_played', 'coverage')}, indent=1))
    print(f"{len(rep['broken'])} rules broken" + ''.join(f"\n  {b['rule']}: {b['path']}" for b in rep['broken']))


# ======================================================================= adapter
# Bunny Quest: what a cell is, the rules every frame must keep, how to play.

ROM = os.path.join(ROOT, 'BunnyQuest.gbc')
NAME = 'bunnyquest'
SYMS = json.load(open(os.path.join(ROOT, 'BunnyQuest.sym.json')))
STATES = (0, 1, 2, 3, 4)                # title, play, map, tree, album
MAX_LEVEL, MAX_RANK = 20, 3
NUM_BIOMES = 9


def syms_of(mc):
    return getattr(mc, 'syms', SYMS)     # playbot's Game may run another ROM


def rd(mc, name):
    return mc.m[syms_of(mc)[name]]


def rd_opt(mc, name, default=0):
    s = syms_of(mc)
    return mc.m[s[name]] if name in s else default


def dead_end(mc):
    """1 on a dead end of the world maze (one side open), else 0."""
    return int(rd_opt(mc, 'wSides', 15) in (1, 2, 4, 8))


def boot(mc):
    for _ in range(120):
        mc.step()


def cell(mc):
    st = rd(mc, 'wGameState')
    if st not in STATES:
        return None
    if st == 0:
        return ('title', rd(mc, 'wPlayer'))
    mode, lv = rd(mc, 'wMode'), rd(mc, 'wLevel')
    if st == 1:
        if rd(mc, 'wScrollDir'):
            return None
        # level and stars toward the next one, so calming critters is progress
        return ('play', mode, rd_opt(mc, 'wUnder'), rd(mc, 'wBiome'),
                rd(mc, 'wRegionX') // 2, rd(mc, 'wRegionY') // 2,
                lv, rd(mc, 'wXP') // 4 if mode else 0, rd(mc, 'wWeapon'), dead_end(mc))
    return (('', 'play', 'map', 'tree', 'album')[st], mode, lv)


def depth(c):
    """A pull toward cells deep in the game (higher levels, rooms below)."""
    if c[0] == 'play':
        return 0.12 * c[6] + 0.03 * c[7] + 0.4 * c[2] + 0.1 * (c[8] > 0)
    if c[0] in ('tree', 'album'):
        return 0.1 * c[2]
    return 0


def coverage(cells):
    play = [c for c in cells if c[0] == 'play']
    adv = [c for c in play if c[1] == 1]
    return {
        'screens_kinds': sorted({c[0] for c in cells}),
        'biomes_cuddle': sorted({c[3] for c in play if c[1] == 0}),
        'biomes_adventure': sorted({c[3] for c in adv}),
        'underground_cells': sum(1 for c in adv if c[2]),
        'dead_end_cells': sum(1 for c in play if c[9]),
        'levels_reached': sorted({c[6] for c in adv}),
        'weapons_used': sorted({c[8] for c in adv}),
        'players': sorted({c[1] for c in cells if c[0] == 'title'}),
    }


BIOMES = ('meadow', 'beach', 'forest', 'mountain', 'lake', 'village', 'cave', 'desert', 'castle')


def showcase(cells):
    """Up to eight cells for the contact sheet: the deepest of each kind."""
    adv = sorted((c for c in cells if c[0] == 'play' and c[1] == 1), key=lambda c: (c[6], c[7]), reverse=True)
    out, used = [], set()

    def take(c, label):
        if c is not None and c not in used:
            used.add(c)
            out.append((c, label))

    def first(seq):
        return next(iter(seq), None)

    def name(c):
        return f"Adventure L{c[6]} {BIOMES[c[3] % 9]}"
    c = first(adv)
    take(c, name(c) + ' (deepest)' if c else '')
    c = first(x for x in adv if x[2])
    take(c, name(c) + ' underground' if c else '')
    c = first(x for x in adv if x[9])
    take(c, name(c) + ' dead end' if c else '')
    seen = {adv[0][3]} if adv else set()
    for x in adv:
        if len(out) >= 5:
            break
        if x[3] not in seen and not x[2]:
            seen.add(x[3])
            take(x, name(x))
    for kind, label in (('tree', 'skill tree'), ('album', 'treasure album'), ('map', 'map')):
        c = first(sorted((x for x in cells if x[0] == kind), key=lambda x: x[2], reverse=True))
        take(c, f"{label}, level {c[2]}" if c else '')
    c = first(x for x in cells if x[0] == 'play' and x[1] == 0)
    take(c, f"Cuddle {BIOMES[c[3] % 9]}" if c else '')
    return out[:8]


def feet_clear(mc):
    x, y = rd(mc, 'wPlayerX'), rd(mc, 'wPlayerY')
    base = syms_of(mc)['wCells']
    for fx, fy in ((x + 3, y + 6), (x + 12, y + 6), (x + 3, y + 15), (x + 12, y + 15)):
        i = (fy >> 4) * 10 + (fx >> 4)
        if 0 <= i < 80 and mc.m[base + i] >= 2:
            return False
    return True


def bcd(v):
    return (v >> 4) < 10 and (v & 15) < 10


class Checks:
    """Rules every frame must keep. frame() returns the first broken one or None.
    Add a rule: a line in frame() with a name, and a test that it can break
    (tests/test_replays.py makes a replay that breaks each one on purpose)."""

    SCREEN_EVERY = 30

    def __init__(self, mc):
        self.mc = mc
        self.reset()

    def reset(self):
        self.last_frame_byte = None
        self.frozen = 0
        self.level = None
        self.points = None
        self.wall = 0
        self.blank = 0
        self.last_state = None

    def wants_screen(self, frame):
        return frame % self.SCREEN_EVERY == 0

    def broke(self, rule, detail='', where=None):
        return {'rule': rule, 'frame': self.mc.frame - 1, 'detail': str(detail), 'where': where}

    def frame(self):
        mc = self.mc
        if mc.frame < 120:
            return None
        pc = mc.pc
        if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFFFE):
            return self.broke('cpu-left-rom', hex(pc), where=hex(pc))
        st = rd(mc, 'wGameState')
        if st not in STATES:
            return self.broke('bad-game-state', st)
        if rd(mc, 'wJobLate'):
            return self.broke('vblank-overrun', 'a drawing job ended after VBlank')
        # the main loop must keep counting frames (no hang)
        fb = rd(mc, 'wFrame')
        if fb == self.last_frame_byte and mc.m[0xFF40] & 0x80:
            self.frozen += 1
            if self.frozen > 120:
                return self.broke('main-loop-hung', f'wFrame stuck at {fb} for 2 s')
        else:
            self.frozen = 0
        self.last_frame_byte = fb
        if not (bcd(rd(mc, 'wCarrotsHi')) and bcd(rd(mc, 'wCarrotsLo'))):
            return self.broke('carrots-not-bcd', (rd(mc, 'wCarrotsHi'), rd(mc, 'wCarrotsLo')))
        if rd(mc, 'wCritCount') > 3:
            return self.broke('too-many-critters', rd(mc, 'wCritCount'))
        if rd(mc, 'wPlayer') > 2:
            return self.broke('bad-player', rd(mc, 'wPlayer'))
        if st != 0:
            lv = rd(mc, 'wLevel')
            if not 1 <= lv <= MAX_LEVEL:
                return self.broke('level-out-of-range', lv)
            if rd(mc, 'wWeapon') > 3:
                return self.broke('bad-weapon', rd(mc, 'wWeapon'))
            ranks = [mc.m[syms_of(mc)['wRanks'] + i] for i in range(9)]
            if max(ranks) > MAX_RANK:
                return self.broke('rank-over-max', ranks)
            # the level only goes down with a new world, which passes the title
            if self.level is not None and lv < self.level and self.last_state != 0:
                return self.broke('level-went-down', (self.level, lv))
            self.level = lv
        else:
            self.level = None
        self.last_state = st
        # the bunny's feet never stay inside an obstacle
        if st == 1 and not rd(mc, 'wScrollDir') and mc.m[0xFF40] & 0x80:
            if not feet_clear(mc):
                self.wall += 1
                if self.wall > 8:
                    return self.broke('stuck-in-wall',
                                      (rd(mc, 'wRegionX'), rd(mc, 'wRegionY'), rd(mc, 'wPlayerX'), rd(mc, 'wPlayerY')),
                                      where=(rd(mc, 'wBiome'), rd_opt(mc, 'wUnder'), rd_opt(mc, 'wSides', 15)))
            else:
                self.wall = 0
        # the screen is never one flat colour for seconds while the LCD is on
        if self.wants_screen(mc.frame - 1):
            on = mc.m[0xFF40] & 0x80
            flat = on and len(set(map(tuple, mc.pb.screen.ndarray[::6, ::6, :3].reshape(-1, 3).tolist()))) <= 1
            self.blank = self.blank + 1 if flat else 0
            if self.blank * self.SCREEN_EVERY > 180:
                return self.broke('blank-screen', f'state {st}, one colour for 3 s')
        return None


class BotView:
    """Lets a playbot.Bot drive a Machine: the same calls as playbot.Game, but
    every frame is recorded and goes through the explorer's checks."""

    def __init__(self, ex, out_dir):
        self.ex, self.mc, self.out = ex, ex.mc, out_dir
        self.m = self.mc.m
        self.pb = self.mc.pb
        self.syms = SYMS
        self.held = set()

    @property
    def frame(self):
        return self.mc.frame

    def __getitem__(self, name):
        return self.m[SYMS[name]]

    def __setitem__(self, name, value):
        self.mc.poke(SYMS[name], value)

    def get(self, name, default=0):
        return self[name] if name in SYMS else default

    def tick(self, n=1):
        for _ in range(n):
            self.mc.step(render=self.ex.checks.wants_screen(self.mc.frame))
            self.ex.after_frame(self.out)

    def hold(self, buttons):
        self.held = set(buttons)
        self.mc.set(mask_of(buttons))

    def press(self, button, frames=2):
        self.hold([button])
        self.tick(frames)
        self.hold([])
        self.tick(1)

    def crit(self, i):
        import playbot
        base = SYMS['wCritters'] + i * 10
        return {f: self.m[base + n] for n, f in enumerate(playbot.FIELDS)}

    def ranks(self):
        return [self.m[SYMS['wRanks'] + i] for i in range(9)]

    def cells(self):
        return [self.m[SYMS['wCells'] + i] for i in range(80)]


class Policy:
    """How the explorer plays a burst. Some bursts are playbot's careful or
    rusher bot (so the explorer earns stars, levels and skills and gets into
    the later game); the rest are random play with some sense: a direction
    held for a while, B (shoot) and A (hop) often, Start and Select now and
    then (menus, the tree, the map, the title), sometimes nothing."""

    def __init__(self, rng):
        self.rng = rng
        self.reset()

    def reset(self):
        self.left = 0
        self.mask = 0
        r = self.rng.random()
        self.kind = 'careful' if r < 0.45 else 'rusher' if r < 0.55 else 'random'

    def drive(self, ex, end, out_dir):
        mc = ex.mc
        if self.kind == 'random' or rd(mc, 'wMode') != 1 or rd(mc, 'wGameState') not in (1, 3):
            return False
        import playbot
        bot = playbot.Bot(self.kind, 0, self.rng.choice(('puff', 'fizz', 'acorn', 'wand')),
                          rng_seed=self.rng.randrange(1 << 30))
        g = bot.g = BotView(ex, out_dir)
        while rd(mc, 'wScrollDir'):
            g.tick()
        bot.enter_screen()
        while mc.frame < end:
            st = g['wGameState']
            if st == 3:
                bot.tree_step()
                continue
            if st != 1:
                return True             # left play: the random policy can take it from here
            if g['wScrollDir']:
                g.tick()
                continue
            if bot.where() != bot.region:
                bot.enter_screen()
            bot.act()
            g.tick()
        g.hold([])
        return True

    def next(self, mc):
        if self.left <= 0:
            r = self.rng
            self.left = r.choice((3, 6, 10, 20, 40, 80))
            m = 0
            if r.random() < 0.7:
                m |= BIT[r.choice(('up', 'down', 'left', 'right'))]
            if r.random() < 0.4:
                m |= BIT['b']
            if r.random() < 0.25:
                m |= BIT['a']
            x = r.random()
            if x < 0.03:
                m, self.left = BIT['start'], r.choice((3, 3, 200))   # long Start: back to title
            elif x < 0.05:
                m, self.left = BIT['select'], r.choice((3, 3, 100))
            elif x < 0.12:
                m = 0
            self.mask = m
        self.left -= 1
        # shooting needs presses, not a held button
        if self.mask & BIT['b'] and self.left % 8 >= 4:
            return self.mask & ~BIT['b']
        return self.mask


ADAPTER = sys.modules[__name__]

if __name__ == '__main__':
    main(ADAPTER)

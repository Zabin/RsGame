#!/usr/bin/env python3
"""Play-testing bots for Adventure mode, run on the real ROM in PyBoy.

Each bot plays like a kind of parent and logs what happened, so the numbers in
tools/balance.py can be checked against real play (and against the model in
tools/montecarlo.py):

  careful  lines up on a critter, shoots, hops a leap, picks up carrots and
           gifts, spends points on a build, then walks on to the next screen
           (and goes down each burrow it finds, for the treasure, then back up)
  rusher   heads for the carrot and the next screen, shoots only when a critter
           happens to be in line, never hops
  masher   random buttons, a few at a time (looks for crashes and stuck spots)

Every frame goes through the rules in tools/explore.py (Checks). A run that
breaks one stops there and is saved as a replay (the buttons of every frame and
the RAM the bot set), which `python3 tools/explore.py --replay FILE` plays again.

    python3 tools/playbot.py                 # every style, a few seeds
    python3 tools/playbot.py --minutes 10 --seeds 8 --json out.json
    python3 tools/playbot.py --record DIR    # keep a replay of every run
"""
import argparse
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import balance  # noqa: E402
import explore  # noqa: E402

ROM = os.path.join(ROOT, 'BunnyQuest.gbc')
SYMS = json.load(open(os.path.join(ROOT, 'BunnyQuest.sym.json')))

CR_WANDER, CR_HAPPY, CR_WARN, CR_LEAP, CR_REST, CR_DIZZY = 1, 2, 3, 4, 5, 6
FIELDS = ('x', 'y', 'state', 'timer', 'dir', 'sx', 'sy', 'face', 'hp', 'flash')
DIRS = ('up', 'down', 'left', 'right')
SK = {n: i for i, (n, _, _) in enumerate(balance.SKILLS)}

# the order a bot spends its points in (each name is one point), shared with the model
from montecarlo import BUILDS, best_distance, next_skill  # noqa: E402


class Game:
    def __init__(self, path, syms=SYMS, cgb=True):
        from pyboy import PyBoy
        self.syms = syms
        self.pb = PyBoy(path, window='null', sound_emulated=False, cgb=cgb)
        self.pb.set_emulation_speed(0)
        self.m = self.pb.memory
        self.held = set()
        self.frame = 0
        self.masks = bytearray()        # buttons held on each frame, for a replay
        self.pokes = []                 # RAM the bot set: [frame, address, value]
        self.checks = None              # explore.Checks, once play starts
        self.broken = None
        self.tick(120)

    def __getitem__(self, name):
        return self.m[self.syms[name]]

    def __setitem__(self, name, value):
        self.pokes.append([self.frame, self.syms[name], value])
        self.m[self.syms[name]] = value

    @property
    def pc(self):
        return self.pb.register_file.PC

    def get(self, name, default=0):
        """For names an older ROM may not have (the rooms below)."""
        return self[name] if name in self.syms else default

    def tick(self, n=1):
        mask = explore.mask_of(self.held)
        for _ in range(n):
            self.masks.append(mask)
            self.pb.tick()
            self.frame += 1
            if self.checks and not self.broken:
                self.broken = self.checks.frame()

    def hold(self, buttons):
        """Hold exactly these buttons from now on."""
        buttons = set(buttons)
        for b in self.held - buttons:
            self.pb.button_release(b)
        for b in buttons - self.held:
            self.pb.button_press(b)
        self.held = buttons

    def press(self, button, frames=2):
        self.hold([button])
        self.tick(frames)
        self.hold([])
        self.tick(1)

    def crit(self, i):
        base = self.syms['wCritters'] + i * 10
        return {f: self.m[base + n] for n, f in enumerate(FIELDS)}

    def ranks(self):
        return [self.m[self.syms['wRanks'] + i] for i in range(9)]

    def cells(self):
        return [self.m[self.syms['wCells'] + i] for i in range(80)]

    def stop(self):
        self.pb.stop(save=False)


def learnable(g, skill):
    """Mirror of SkillState: can a point go into this skill now?"""
    rk, level = g.ranks(), g['wLevel']
    if rk[skill] >= balance.MAX_RANK:
        return False
    if skill < 3:                       # the WEAPON branch is always open
        return True
    tier = skill % 3
    if tier == 1 and (level < balance.TIER2_LEVEL or rk[skill - 1] == 0):
        return False
    if tier == 2 and (level < balance.TIER3_LEVEL or rk[skill - 1] == 0):
        return False
    return True


class Bot:
    def __init__(self, style, seed, build='puff', rng_seed=1, rom=ROM):
        self.rom = rom
        self.syms = json.load(open(os.path.splitext(rom)[0] + '.sym.json'))
        self.style, self.seed, self.build = style, seed, build
        self.rnd = random.Random(rng_seed)
        self.been_down = set()
        self.visits = {}                # screens walked into, for picking a way on
        self.region = None
        self.log = {
            'style': style, 'seed': seed, 'build': build,
            'calms': [], 'hits': 0, 'bubble_saves': 0, 'gifts': 0, 'screens': 0,
            'level_at': {}, 'stuck_screens': 0, 'gave_up': 0, 'crash': None,
            'tree_visits': 0, 'max_tier': 0, 'shots_fired': 0,
            'burrows_seen': 0, 'rooms': 0, 'treasures': 0, 'room_hits': 0, 'burrows_missed': 0,
            'broken': None,
        }

    # ------------------------------------------------------------ start-up
    def start(self):
        g = self.g = Game(self.path, self.syms)
        g.press('right')                # Adventure
        g.press('start')
        g.tick(10)
        hi, lo = self.seed >> 8, self.seed & 0xFF
        g['wSeedHi'], g['wSeedLo'] = hi, lo
        g['wMusBiome'] = 0xFE
        # walk in from the left so the world is drawn from the new seed
        g['wRegionX'], g['wPlayerX'], g['wPlayerY'] = 0xFF, 144, 56
        g.hold(['right'])
        for _ in range(120):
            g.tick()
            if g['wRegionX'] == 0 and g['wScrollDir'] == 0:
                break
        g.hold([])
        self.enter_screen()

    def enter_screen(self):
        g = self.g
        self.screen_start = g.frame
        old = self.region
        self.region = self.where()
        self.came_from = 0              # the side walked in by (E 1, S 2, W 4, N 8)
        if old and not old[2] and not self.region[2]:
            dx, dy = (self.region[0] - old[0]) & 255, (self.region[1] - old[1]) & 255
            self.came_from = {(1, 0): 4, (255, 0): 1, (0, 1): 8, (0, 255): 2}.get((dx, dy), 0)
        if not self.region[2]:
            self.visits[self.region[:2]] = self.visits.get(self.region[:2], 0) + 1
        self.exit = None
        self.under = g.get('wUnder')
        if self.under:
            self.log['rooms'] += 1
            self.been_down.add(self.region[:2])   # once a screen is enough
        else:
            self.log['screens'] += 1
            self.log['burrows_seen'] += g.get('wBurrowHere')
        self.log['max_tier'] = max(self.log['max_tier'], g['wTier'])
        self.engaged = {}
        self.detour = 0
        self.last_pos = (g['wPlayerX'], g['wPlayerY'])
        self.still = 0
        self.giving_up = False
        self.burrow_from = 0

    # ------------------------------------------------------------ helpers
    def where(self):
        g = self.g
        return g['wRegionX'], g['wRegionY'], g.get('wUnder')

    def player(self):
        return self.g['wPlayerX'], self.g['wPlayerY']

    def hostile(self):
        g = self.g
        out = []
        for i in range(g['wCritCount']):
            c = g.crit(i)
            if c['hp'] > 0:
                out.append((i, c))
        return out

    def steer(self, tx, ty, slack=3):
        """D-pad buttons that walk the bunny toward (tx, ty), around obstacles
        (a breadth-first search over the screen's 10x8 blocks)."""
        px, py = self.player()
        start = ((px + 8) // 16, (py + 11) // 16)
        goal = (min(9, max(0, (tx + 8) // 16)), min(7, max(0, (ty + 8) // 16)))
        if start != goal:
            nxt = self.next_cell(start, goal)
            if nxt is not None:
                return self.go(nxt[0] * 16, nxt[1] * 16, 1)
        return self.go(tx, ty, slack)

    def next_cell(self, start, goal, edges=False):
        """The next block on a shortest path. The bot keeps off the screen's
        edge rows and columns when it can: lining up on row 0 means standing at
        y = 0, a pixel from walking off the screen."""
        cells = self.g.cells()
        free = [c < 2 for c in cells]
        if not edges:
            for i in range(80):
                r, c = divmod(i, 10)
                if (r in (0, 7) or c in (0, 9)) and (c, r) not in (start, goal):
                    free[i] = False
        prev = {start: None}
        todo = [start]
        for cur in todo:
            if cur == goal:
                break
            x, y = cur
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= n[0] < 10 and 0 <= n[1] < 8 and n not in prev and free[n[1] * 10 + n[0]]:
                    prev[n] = cur
                    todo.append(n)
        if goal not in prev:
            return None if edges else self.next_cell(start, goal, True)
        cur = goal
        while prev[cur] != start and prev[cur] is not None:
            cur = prev[cur]
        return cur

    def go(self, tx, ty, slack):
        px, py = self.player()
        tx = max(tx, 3)                     # inside stay_on_screen's margin
        b = []
        if tx > px + slack:
            b.append('right')
        elif tx < px - slack:
            b.append('left')
        if ty > py + slack:
            b.append('down')
        elif ty < py - slack:
            b.append('up')
        return b

    # ------------------------------------------------------------ the tree
    def tree_step(self):
        g = self.g
        if g['wPoints'] == 0:
            g.press('b')
            return
        want = next_skill(BUILDS[self.build], g.ranks(), g['wLevel'])
        if want is None:
            g.press('b')
            return
        cur = g['wTreeCur']
        if cur // 3 < want // 3:
            g.press('right')
        elif cur // 3 > want // 3:
            g.press('left')
        elif cur % 3 < want % 3:
            g.press('down')
        elif cur % 3 > want % 3:
            g.press('up')
        else:
            g.press('a')
            g.tick(2)

    # ------------------------------------------------------------ one decision
    def act(self):
        g = self.g
        px, py = self.player()
        if self.style == 'masher':
            if g.frame % 7 == 0:
                pool = ['a', 'b', 'start', 'select'] + list(DIRS)
                g.hold(self.rnd.sample(pool, self.rnd.randrange(0, 4)))
            return

        if g['wPoints'] and self.style in ('careful', 'rusher') and not self.danger():
            g.hold([])
            g.press('start')
            self.log['tree_visits'] += 1
            return

        buttons = []
        leaving = False
        # a leap is coming: the careful bot hops it, or steps out of the way
        # of one that is about to come (it lands where the bunny was)
        if self.style == 'careful' and self.danger() and g['wHop'] == 0:
            g.hold(['a'])
            return
        if self.style == 'careful':
            side = self.sidestep()
            if side:
                g.hold(self.stay_on_screen(self.unstick(side)))
                return

        foes = self.hostile()
        if g.frame - self.screen_start > 60 * 45:
            if not self.giving_up:
                self.giving_up = True
                self.log['gave_up'] += 1
            foes = []
        if self.style == 'rusher':
            foes = [f for f in foes if self.in_line(f[1])]

        if foes:
            i, c = min(foes, key=lambda f: abs(f[1]['x'] - px) + abs(f[1]['y'] - py))
            self.engaged.setdefault(i, g.frame)
            buttons = self.fight(c)
        elif self.giving_up and self.under:     # 45 s in a room: back up
            buttons = self.burrow(px, py)
            if buttons is None:
                return
        elif self.giving_up:                # 45 s on one screen: just leave
            leaving = True
            buttons = self.leave(px, py)
        elif self.style == 'careful' and g['wBalState'] == 1:
            buttons = self.shoot_balloon()
        elif g['wBalState'] == 3:
            buttons = self.steer(g['wBalX'] - 4, g['wBalY'])
        elif g['wCarrotHere']:
            buttons = self.steer(g['wCarrotX'], g['wCarrotY'], 2)
        elif g['wDropHere']:
            buttons = self.steer(g['wDropX'], g['wDropY'], 2)
        elif self.under or (self.style == 'careful' and g.get('wBurrowHere')
                            and self.region[:2] not in self.been_down):
            buttons = self.burrow(px, py)   # down to the room, or back up
            if buttons is None:
                return
        else:
            leaving = True
            buttons = self.leave(px, py)
        buttons = self.unstick(buttons)
        if not leaving:
            buttons = self.stay_on_screen(buttons)
        g.hold(buttons)

    def burrow(self, px, py):
        """Walk onto the burrow (or a room's way up) and press A on it.
        Returns None once A is held this frame."""
        g = self.g
        bx, by = g['wBurrowX'], g['wBurrowY']
        if not self.under:
            self.burrow_from = self.burrow_from or g.frame
            if g.frame - self.burrow_from > 60 * 20:  # boxed in by the edge rows,
                self.been_down.add(self.region[:2])  # where this bot is clumsy
                self.log['burrows_missed'] += 1
                return []
        if abs(bx - px) < 6 and abs(by - py) < 6 and g['wHop'] == 0:
            g.hold(['a'] if g.frame % 2 else [])   # a fresh press every other frame
            return None
        return self.steer(bx, by, 2)

    def pick_exit(self):
        """A way on through the world maze (Adventure walls off some sides):
        the open side whose screen this bot has walked into least, not the one
        it came in by unless that is the only way."""
        sides = self.g.get('wSides', 15) or 15
        ways = [s for s in (1, 2, 4, 8) if sides & s]
        if len(ways) > 1 and self.came_from in ways:
            ways.remove(self.came_from)
        x, y = self.region[0], self.region[1]
        step = {1: (1, 0), 2: (0, 1), 4: (-1, 0), 8: (0, -1)}
        seen = lambda s: self.visits.get(((x + step[s][0]) & 255, (y + step[s][1]) & 255), 0)
        least = min(seen(s) for s in ways)
        return self.rnd.choice([s for s in ways if seen(s) == least])

    def leave(self, px, py):
        if self.exit is None:
            self.exit = self.pick_exit()
        s = self.exit
        if s == 1:                          # find the way to that edge (round walls)
            if px < 134 or abs(py - 56) > 3:
                return self.stay_on_screen(self.steer(144, 56))
            return ['right']
        if s == 4:
            if px > 7 or abs(py - 56) > 3:
                return self.stay_on_screen(self.steer(0, 56))
            return ['left']
        if s == 8:
            if py > 5 or abs(px - 72) > 3:
                return self.stay_on_screen(self.steer(72, 0))
            return ['up']
        if py < 103 or abs(px - 72) > 3:
            return self.stay_on_screen(self.steer(72, 112))
        return ['down']

    def stay_on_screen(self, buttons):
        """Only the walk to the next screen may cross an edge: backing away
        from a critter or a detour near an edge turns along it instead."""
        px, py = self.player()
        out = []
        for b in buttons:
            # a margin of 3 (not on the right, where the bot leaves): ZOOM
            # walks 2 pixels a frame and the buttons held now are read a
            # frame later, so the bot could slip over an edge and back
            if (b == 'left' and px <= 3) or (b == 'right' and px >= 143):
                b = 'down' if py < 56 else 'up'
            elif (b == 'up' and py <= 3) or (b == 'down' and py >= 108):
                b = 'right' if px < 72 else 'left'
            out.append(b)
        if 'up' in out and 'down' in out:
            out.remove('up')
        if 'left' in out and 'right' in out:
            out.remove('left')
        return out

    def danger(self):
        px, py = self.player()
        for _, c in self.hostile():
            d = max(abs(c['x'] - px), abs(c['y'] - py))
            if c['state'] == CR_LEAP and d < 24:
                return True
            if c['state'] == CR_WARN and c['timer'] <= 2 and d < 36:
                return True
        return False

    def sidestep(self):
        px, py = self.player()
        for _, c in self.hostile():
            if c['state'] == CR_WARN and c['timer'] <= 24 and \
                    max(abs(c['x'] - px), abs(c['y'] - py)) < 48:
                if abs(c['x'] - px) >= abs(c['y'] - py):
                    return ['down'] if py < 56 else ['up']
                return ['right'] if px < 72 else ['left']
        return None

    def in_line(self, c):
        px, py = self.player()
        return abs(c['y'] - py) <= 5 or abs(c['x'] - px) <= 5

    def reach(self):
        """Where this weapon is best fired from, plus a little slack."""
        g = self.g
        w = g['wWeapon']
        return best_distance(w, g.ranks()[w - 1] if w else 0) + 6

    def fight(self, c):
        g = self.g
        reach = self.reach()
        px, py = self.player()
        dx, dy = c['x'] - px, c['y'] - py
        if not self.clear(c):               # a hedge in the way: walk round it
            return self.steer(c['x'], c['y'], 2)
        if abs(dx) >= abs(dy):              # shoot sideways
            if abs(dy) > 4:
                return self.steer(px, c['y'], 2)
            if abs(dx) < 12 and self.room(-16 if dx > 0 else 16, 0):
                return ['left'] if dx > 0 else ['right']   # too close: back off
            if abs(dx) > reach:        # out of range: walk closer
                return ['right'] if dx > 0 else ['left']
            aim = 0 if dx > 0 else 4
            face = 'right' if dx > 0 else 'left'
        else:                               # shoot up or down
            if abs(dx) > 4:
                return self.steer(c['x'], py, 2)
            if abs(dy) < 12 and self.room(0, -16 if dy > 0 else 16):
                return ['up'] if dy > 0 else ['down']
            if abs(dy) > reach:
                return ['down'] if dy > 0 else ['up']
            aim = 2 if dy > 0 else 6
            face = 'down' if dy > 0 else 'up'
        if g['wAim'] != aim:
            return [face]                   # one frame of the d-pad turns the bunny
        if g['wFireCD'] == 0:
            self.log['shots_fired'] += 1
        return ['b']

    def clear(self, c):
        """No obstacle between the bunny and the critter (shots stop at one)."""
        px, py = self.player()
        ax, ay, bx, by = px + 8, py + 8, c['x'] + 8, c['y'] + 8
        cells = self.g.cells()
        for k in range(1, 16):
            x, y = ax + (bx - ax) * k // 16, ay + (by - ay) * k // 16
            if 0 <= x < 160 and 0 <= y < 128 and cells[(y // 16) * 10 + x // 16] >= 2:
                return False
        return True

    def room(self, ddx, ddy):
        """Is there a free block to back into? In a hedge maze's corridor
        there often is not, and then the bot stands and shoots."""
        px, py = self.player()
        cx, cy = (px + 8 + ddx) // 16, (py + 11 + ddy) // 16
        if not (0 <= cx < 10 and 0 <= cy < 8):
            return False
        return self.g.cells()[cy * 10 + cx] < 2

    def shoot_balloon(self):
        g = self.g
        px, py = self.player()
        bx, by = g['wBalX'] - 8, g['wBalY']
        if abs(bx - px) > 3:
            return self.steer(bx, py, 2)
        if g['wAim'] != 6:
            return ['up']
        return ['b']

    def unstick(self, buttons):
        """Walk around an obstacle: if the bunny has not moved for a while,
        try a random sideways direction for a few frames."""
        g = self.g
        pos = self.player()
        moving = any(b in DIRS for b in buttons)
        if self.detour:
            self.detour -= 1
            return [self.detour_dir]
        if moving and pos == self.last_pos and g['wKnock'] == 0:
            self.still += 1
        else:
            self.still = 0
        self.last_pos = pos
        if self.still > 12:
            self.still = 0
            self.detour = self.rnd.randrange(10, 30)
            self.detour_dir = self.rnd.choice(DIRS)
            return [self.detour_dir]
        return buttons

    # ------------------------------------------------------------ the run
    def run(self, frames):
        self.path = os.path.join('/tmp', f'bq-bot-{os.getpid()}.gbc')
        import shutil
        shutil.copy(self.rom, self.path)
        ram = self.path + '.ram'
        if os.path.exists(ram):
            os.remove(ram)
        self.start()
        g = self.g
        prev = {'blink': 0, 'bubbles': g['wBubbles'], 'hp': {}, 'level': g['wLevel'],
                'bal': g['wBalState']}
        self.log['level_at'][1] = 0
        g.checks = explore.Checks(g)
        end = g.frame + frames
        while g.frame < end:
            if g.broken:
                self.log['broken'] = g.broken
                break
            state = g['wGameState']
            if state == 3:
                if self.style == 'masher':
                    self.act()
                    g.tick()
                else:
                    self.tree_step()
                continue
            if state == 2:
                g.press('b')
                g.tick(2)
                continue
            if state != 1:
                g.press('start')
                continue
            if g['wScrollDir']:
                g.tick()
                continue
            if self.where() != self.region:
                if g.frame - self.screen_start > 60 * 60:
                    self.log['stuck_screens'] += 1
                self.enter_screen()
                prev['hp'] = {}
                prev['bal'] = g['wBalState']
            self.act()
            g.tick()
            pc = g.pb.register_file.PC
            if not (pc < 0x8000 or 0xFF80 <= pc <= 0xFF8A):
                self.log['crash'] = (g.frame, pc)
                break
            # what happened this frame
            blink = g['wBlink']
            if blink > prev['blink'] and g['wKnock']:
                self.log['hits'] += 1
                self.log['room_hits'] += bool(self.under)
            prev['blink'] = blink
            bub = g['wBubbles']
            if bub < prev['bubbles']:
                self.log['bubble_saves'] += 1
            prev['bubbles'] = bub
            for i in range(g['wCritCount']):
                hp = g.crit(i)['hp']
                was = prev['hp'].get(i)
                if was and hp == 0:
                    start = self.engaged.get(i, self.screen_start)
                    self.log['calms'].append((g['wTier'], g.frame - start))
                prev['hp'][i] = hp
            lv = g['wLevel']
            if lv > prev['level']:
                for k in range(prev['level'] + 1, lv + 1):
                    self.log['level_at'][k] = g.frame
                prev['level'] = lv
            treasure = self.under and g['wCarrotHere']
            if prev.get('treasure') and not treasure and self.under and self.where() == self.region:
                self.log['treasures'] += 1
            prev['treasure'] = treasure
            bal = g['wBalState']
            if prev['bal'] == 3 and bal == 0:   # a star gift picked up
                self.log['gifts'] += 1
            prev['bal'] = bal
        self.log['frames'] = frames
        self.replay = (bytes(g.masks), g.pokes)
        self.log['level'] = g['wLevel']
        self.log['ranks'] = g.ranks()
        w = g['wWeapon']
        self.log['weapon'] = (balance.WEAPONS[w], g.ranks()[w - 1] if w else 0)
        self.log['carrots'] = int(f"{g['wCarrotsHi']:02X}{g['wCarrotsLo']:02X}")
        g.stop()
        for f in (self.path, ram):
            if os.path.exists(f):
                os.remove(f)
        return self.log


def summary(logs):
    out = {}
    for style in sorted({(lg['style'], lg['build']) for lg in logs}):
        ls = [lg for lg in logs if (lg['style'], lg['build']) == style]
        style = f"{style[0]} {style[1]}"
        mins = ls[0]['frames'] / 3600
        calms = [c for lg in ls for c in lg['calms']]
        by_tier = {}
        for t, f in calms:
            by_tier.setdefault(t, []).append(f / 60)
        row = {
            'runs': len(ls), 'minutes_each': round(mins, 1),
            'level_mean': round(statistics.mean(lg['level'] for lg in ls), 1),
            'level_range': (min(lg['level'] for lg in ls), max(lg['level'] for lg in ls)),
            'screens_per_min': round(statistics.mean(lg['screens'] for lg in ls) / mins, 1),
            'calms_per_min': round(len(calms) / len(ls) / mins, 2),
            'hits_per_min': round(sum(lg['hits'] for lg in ls) / len(ls) / mins, 2),
            'bubble_saves': sum(lg['bubble_saves'] for lg in ls),
            'gifts_per_run': round(statistics.mean(lg['gifts'] for lg in ls), 1),
            'max_tier': max(lg['max_tier'] for lg in ls),
            'gave_up_screens': sum(lg['gave_up'] for lg in ls),
            'stuck_screens': sum(lg['stuck_screens'] for lg in ls),
            'crashes': [lg['crash'] for lg in ls if lg['crash']],
            'rules_broken': [lg['broken']['rule'] for lg in ls if lg.get('broken')],
            'seconds_to_calm_by_tier': {t: round(statistics.median(v), 1) for t, v in sorted(by_tier.items())},
        }
        lv_min = {}
        for lg in ls:
            for lv, f in lg['level_at'].items():
                lv_min.setdefault(int(lv), []).append(f / 3600)
        row['minutes_to_level'] = {lv: round(statistics.median(v), 1) for lv, v in sorted(lv_min.items())
                                   if lv in (2, 3, 5, 6, 8, 10, 12, 15, 20) and len(v) * 2 >= len(ls)}
        out[style] = row
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=6)
    ap.add_argument('--seeds', type=int, default=4)
    ap.add_argument('--first', type=int, default=0, help='skip this many seeds (to add runs)')
    ap.add_argument('--styles', default='careful,rusher,masher')
    ap.add_argument('--build', default='puff')
    ap.add_argument('--json')
    ap.add_argument('--rom', default=ROM)
    ap.add_argument('--record', help='keep a replay of every run in this folder')
    a = ap.parse_args()
    frames = int(a.minutes * 3600)
    logs = []
    seeds = [0x1234 + 0x3B1 * k for k in range(a.first, a.first + a.seeds)]
    for style in a.styles.split(','):
        for name in (['mix'] if a.build == 'mix' else a.build.split(',')):
            for k, seed in enumerate(seeds, a.first):
                build = ['puff', 'fizz', 'acorn', 'wand'][k % 4] if name == 'mix' else name
                bot = Bot(style, seed, build, rng_seed=k, rom=a.rom)
                log = bot.run(frames)
                if a.record or log['broken']:
                    out = a.record or os.path.join('/tmp', 'bq-replays')
                    path = os.path.join(out, f"{style}-{seed:04X}-{build}.json")
                    explore.save_replay(path, explore, *bot.replay, log['broken'],
                                        note=f'playbot {style} seed {seed:04X} {build}')
                    if log['broken']:
                        print(f"  broke {log['broken']['rule']} ({log['broken']['detail']}): replay {path}")
                print(f"{style:8s} seed {seed:04X} {build:11s} level {log['level']:2d} "
                      f"screens {log['screens']:3d} calms {len(log['calms']):3d} hits {log['hits']:3d} "
                      f"gifts {log['gifts']:2d} gave up {log['gave_up']} crash {log['crash']}", flush=True)
                logs.append(log)
    s = summary(logs)
    print(json.dumps(s, indent=1))
    if a.json:
        json.dump({'summary': s, 'runs': logs}, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""A fast Monte Carlo model of Adventure mode, for tuning tools/balance.py.

The bots in tools/playbot.py play the real ROM, but slowly and only one way at
a time. This model plays thousands of sessions in seconds with the same
numbers (balance.py) and the same world (worldref.py), so a change to a
constant can be judged before it is built. Its few guesses about the player
(how long lining up a shot takes, how often a shot lands, how often a leap is
dodged) are fitted to what the bots measured.

    python3 tools/montecarlo.py                      # the report
    python3 tools/montecarlo.py --fit /tmp/bots.json # fit the player to bot runs
"""
import argparse
import json
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import balance as B  # noqa: E402
import worldref  # noqa: E402

FPS = 60
WARN_LEN, LEAP_LEN = 40, 16             # from src/critter.asm
SK = {n: i for i, (n, _, _) in enumerate(B.SKILLS)}


class Player:
    """How a kind of parent plays. Times are in seconds."""

    def __init__(self, align=1.6, accuracy=0.55, dodge=0.75, leap_reach=0.25,
                 walk=3.0, balloon=0.7, fights=True, skip=0.0, dig=0.0):
        self.align = align              # to line up on a critter
        self.accuracy = accuracy        # a single shot lands
        self.dodge = dodge              # a leap that would land is hopped or side-stepped
        self.leap_reach = leap_reach    # a leap gets near the bunny at all
        self.walk = walk                # to cross a screen and pick up the carrot
        self.balloon = balloon          # a balloon gets shot before it floats off
        self.fights = fights
        self.skip = skip                # a critter left alone (out of reach, gave up)
        self.dig = dig                  # a burrow is gone down (room, treasure, giant)


# fitted to the careful bot on the real ROM (python3 tools/montecarlo.py --fit bots.json)
# (Dec 22, 2026: refit after the rooms below burrows came in; the careful bot
# goes down every burrow, the rusher never does. Dec 23: refit to the ten
# two-hour bot runs through the world maze, on level at 20 and 60 minutes,
# calms and screens a minute; it was align 3.0, accuracy 0.3, walk 3.0)
CAREFUL = Player(align=1.5, accuracy=0.6, leap_reach=0.15, walk=4.5, skip=0.15, dig=1.0)
RUSHER = Player(align=6.0, accuracy=0.3, dodge=0.0, leap_reach=0.6, walk=8.0, balloon=0.0, skip=0.4)


def learnable(ranks, level, skill):
    if ranks[skill] >= B.MAX_RANK:
        return False
    if skill < 3:                       # the WEAPON branch is open from the start
        return True
    tier = skill % 3
    need = {1: B.TIER2_LEVEL, 2: B.TIER3_LEVEL}.get(tier, 1)
    return level >= need and (tier == 0 or ranks[skill - 1] > 0)


def build(weapon):
    """A weapon first, with GUARD and SPEED between its ranks."""
    w = [weapon] * 3 if weapon else []
    rest = ['BUBBLE', 'ZOOM', 'BUBBLE', 'MEND', 'BUBBLE', 'THORNS', 'ZOOM', 'HOP', 'MEND',
            'THORNS', 'MAGNET', 'ZOOM', 'HOP', 'MEND', 'THORNS', 'MAGNET', 'HOP', 'MAGNET']
    if not w:
        return rest
    return [w[0], 'BUBBLE', w[1], 'ZOOM', w[2]] + rest[2:]


GUARD = ['BUBBLE', 'BUBBLE', 'BUBBLE', 'MEND', 'MEND', 'MEND', 'THORNS', 'THORNS', 'THORNS']
SPEED = ['ZOOM', 'ZOOM', 'ZOOM', 'HOP', 'HOP', 'HOP', 'MAGNET', 'MAGNET', 'MAGNET']


def mix(*parts):
    """Take one point from each part in turn."""
    out, parts = [], [list(p) for p in parts]
    while any(parts):
        for p in parts:
            if p:
                out.append(p.pop(0))
    return out


def next_skill(order, ranks, level):
    """The order is a list of points to spend, in turn. A point whose skill
    is still locked is skipped for now and taken once it opens."""
    seen = {}
    for n in order:
        seen[n] = seen.get(n, 0) + 1
        k = SK[n]
        if seen[n] > ranks[k] and learnable(ranks, level, k):
            return k
    return None


BUILDS = {'puff': build('PUFF'), 'fizz': build('FIZZ'), 'acorn': build('ACORN'), 'wand': build(None)}
# upgrade strategies to compare (tools/strategies.py)
STRATEGIES = {
    'puff-guard': ['PUFF'] * 3 + GUARD + SPEED,
    'puff-speed': ['PUFF'] * 3 + SPEED + GUARD,
    'puff-even': mix(['PUFF'] * 3, GUARD, SPEED),
    'fizz-guard': ['FIZZ'] * 3 + GUARD + SPEED,
    'fizz-speed': ['FIZZ'] * 3 + SPEED + GUARD,
    'acorn-guard': ['ACORN'] * 3 + GUARD + SPEED,
    'acorn-speed': ['ACORN'] * 3 + SPEED + GUARD,
    'guard-first': GUARD + ['PUFF'] * 3 + SPEED,
    'speed-first': SPEED + ['PUFF'] * 3 + GUARD,
    'no-weapon': mix(GUARD, SPEED),
}
BUILDS.update(STRATEGIES)


def volley_hits(w, rank, dist, bal=B):
    """How many shots of one volley reach a critter DIST pixels away, if the
    bunny is lined up on it (a shot turned k sixteenths passes it by
    dist * tan(k * 22.5 degrees))."""
    _, life, _, dirs, wob, fast, _ = bal.weapon(w, rank)
    if dist > life * (4.5 if fast else 3):
        return 0.0
    offs = bal.WOBBLE if wob else [0]
    hit = 0.0
    for d in dirs:
        hit += sum(dist * math.tan(math.pi / 8 * abs(d + o)) <= bal.SHOT_HIT for o in offs) / len(offs)
    return hit


def best_distance(w, rank, bal=B):
    """Where a sensible player stands to shoot: as far off as still lands most
    of what it can, at least 16 and at most 60 pixels."""
    top = max(volley_hits(w, rank, d, bal) for d in range(16, 61, 2))
    # out of a leap's reach (LEAP_LEN steps of 2 pixels) if half still land there
    safe = [d for d in range(2 * LEAP_LEN + 2, 61, 2) if volley_hits(w, rank, d, bal) >= 0.5 * top]
    if safe:
        return max(safe)
    return max(d for d in range(16, 61, 2) if volley_hits(w, rank, d, bal) >= 0.8 * top)


class Session:
    def __init__(self, player, build, seed, rnd, route='maze', bal=B):
        self.p, self.build, self.seed, self.r, self.route, self.B = player, build, seed, rnd, route, bal
        self.level, self.xp, self.points = 1, 0, 0
        self.ranks = [0] * 9
        self.weapon = 0
        self.bubbles = 0
        self.t = 0.0
        self.x, self.y = 0, 0
        self.came_from, self.visits = 0, {(0, 0): 1}
        self.log = {'calms': [], 'hits': 0, 'saves': 0, 'gifts': 0, 'screens': 0,
                    'level_at': {1: 0.0}, 'carrots': 0, 'slow_screens': 0, 'rooms': 0,
                    'treasures': 0, 'giants': 0}

    # --- the game's own rules, from balance.py ---------------------------
    def rank(self, name):
        return self.ranks[SK[name]]

    def spend(self):
        while self.points:
            want = next_skill(BUILDS[self.build], self.ranks, self.level)
            if want is None:
                return
            self.ranks[want] += 1
            self.points -= 1
            if want < 3:
                self.weapon = want + 1
            if want == SK['BUBBLE']:
                self.bubbles += 1

    def gain(self, stars):
        b = self.B
        self.xp += stars
        while self.level < b.MAX_LEVEL and self.xp >= b.LEVEL_NEED[self.level]:
            self.xp -= b.LEVEL_NEED[self.level]
            self.level += 1
            self.points += 1
            self.log['level_at'][self.level] = self.t
        self.spend()

    def next_screen(self):
        if self.route == 'maze':            # through the world maze, as the bots go:
            x, y = self.x & 255, self.y & 255   # the open side least walked into
            sides = worldref.open_sides(self.seed, x, y)
            step = {1: (1, 0), 2: (0, 1), 4: (-1, 0), 8: (0, -1)}
            ways = [s for s in step if sides & s]
            if len(ways) > 1 and self.came_from in ways:
                ways.remove(self.came_from)
            seen = lambda s: self.visits.get(((x + step[s][0]) & 255, (y + step[s][1]) & 255), 0)
            least = min(seen(s) for s in ways)
            s = self.r.choice([w for w in ways if seen(w) == least])
            self.x, self.y = self.x + step[s][0], self.y + step[s][1]
            self.came_from = {1: 4, 4: 1, 2: 8, 8: 2}[s]
            key = (self.x & 255, self.y & 255)
            self.visits[key] = self.visits.get(key, 0) + 1
        elif self.route == 'right':
            self.x += 1
        elif self.route == 'loop':          # stays within a few screens of home
            self.x = (self.x + 1) % 6
        else:                               # wander
            dx, dy = self.r.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
            self.x, self.y = self.x + dx, self.y + dy

    def fight_all(self, crits, tier, zoom, hp_times=1, star_times=1):
        """Calm CRITS critters of this tier, one after another."""
        b, p, r = self.B, self.p, self.r
        w = self.weapon
        rank = self.ranks[w - 1] if w else 0
        cdf, _, dmg, dirs, _, _, _ = b.weapon(w, rank)
        cd = cdf / FPS
        dist = best_distance(w, rank, b)
        per_shot = volley_hits(w, rank, dist, b) / len(dirs)
        reach = min(0.95, p.leap_reach * 48 / dist)     # leaps land more often up close
        hp = b.CRITTER_HP[tier] * hp_times
        cycle = (b.REST_BY_TIER[tier] + WARN_LEN + LEAP_LEN) / FPS

        mend_rate = 1 / (b.MEND_TIME[self.rank('MEND')] * 4 / FPS)
        hop_safe = 1 - (1 - p.dodge) * (b.HOP_RATE[self.rank('HOP')] or 256) / 256
        if not p.dodge:
            hop_safe = 0.0
        for _ in range(crits if p.fights else 0):
            if r.random() < p.skip:
                self.t += 6.0
                continue
            # line up, then shoot until it is calm
            fight = r.expovariate(1 / p.align) / zoom
            left = hp
            # leaps come every cycle while it is fought (up to two critters
            # on the screen may leap); THORNS calms a critter that lands
            leap_every = cycle / min(crits, 2)
            next_leap = r.random() * leap_every
            landed = []
            while left > 0:
                fight += cd
                if r.random() < p.accuracy:           # lined up well enough
                    left -= dmg * sum(r.random() < per_shot for _ in dirs)
                while fight >= next_leap and left > 0:
                    next_leap += leap_every
                    if r.random() > reach or r.random() < hop_safe:
                        continue
                    landed.append(1)
                    if self.rank('THORNS'):
                        left -= b.thorns_damage(self.rank('THORNS'))
            for _ in landed:
                if self.bubbles:
                    self.bubbles -= 1
                    self.log['saves'] += 1
                else:
                    self.log['hits'] += 1
                    self.log['carrots'] -= 1
            self.t += fight
            self.log['calms'].append((tier, fight))
            self.gain(b.STARS_PER_CALM[tier] * star_times)

    # --- one screen ---------------------------------------------------------
    def screen(self):
        b, p, r = self.B, self.p, self.r
        x, y = self.x & 0xFF, self.y & 0xFF
        tier = b.tier(self.x, self.y)
        _, cells, _ = worldref.region(self.seed, x, y, adventure=True)
        crits = len(worldref.critters(self.seed, x, y, cells))
        zoom = 1 + b.ZOOM_BITS[self.rank('ZOOM')] / 8      # extra steps out of 8
        t0 = self.t
        self.t += p.walk / zoom
        self.log['carrots'] += 1
        self.log['screens'] += 1

        gift = worldref.balloon(self.seed, x, y)
        if gift and r.random() < p.balloon:
            self.t += 1.0 / zoom
            self.log['gifts'] += 1
            self.gain(b.GIFT_STARS[tier])

        self.fight_all(crits, tier, zoom)
        # a burrow: down to the room, its critters (DEEP_TIERS tougher, or a
        # sleepy giant far out), the treasure's star gifts, and back up
        if p.dig and worldref.burrow(self.seed, x, y) is not None and r.random() < p.dig:
            deep = min(tier + worldref.DEEP_TIERS, len(b.CRITTER_HP) - 1)
            self.log['rooms'] += 1
            self.t += p.walk / zoom
            if worldref.giant(self.seed, x, y):
                self.log['giants'] += 1
                self.fight_all(1, deep, zoom, hp_times=b.GIANT_HP, star_times=b.GIANT_STARS)
            else:
                self.fight_all(worldref.DEEP_CRITTERS, deep, zoom)
            self.log['treasures'] += 1
            self.gain(worldref.TREASURE_GIFTS * b.GIFT_STARS[deep])
            self.t += p.walk / zoom
        # bubbles come back with time
        mend_rate = 1 / (b.MEND_TIME[self.rank('MEND')] * 4 / FPS)
        cap = self.rank('BUBBLE')
        self.bubbles = min(cap, self.bubbles + int((self.t - t0) * mend_rate + r.random()))
        if self.t - t0 > 45:
            self.log['slow_screens'] += 1
        self.next_screen()

    def run(self, minutes):
        while self.t < minutes * 60:
            self.screen()
        self.log['level'] = self.level
        self.log['ranks'] = self.ranks
        self.log['minutes'] = minutes
        return self.log


def sessions(player, build, minutes, n, route='maze', bal=B, seed0=1):
    out = []
    for k in range(n):
        rnd = random.Random(seed0 * 1000 + k)
        seed = rnd.randrange(65536)
        out.append(Session(player, build, seed, rnd, route, bal).run(minutes))
    return out


def report(logs):
    mins = logs[0]['minutes']
    lv_at = {}
    for lg in logs:
        for lv, t in lg['level_at'].items():
            lv_at.setdefault(lv, []).append(t / 60)
    by_tier = {}
    for lg in logs:
        for tier, f in lg['calms']:
            by_tier.setdefault(tier, []).append(f)
    return {
        'level_mean': round(statistics.mean(lg['level'] for lg in logs), 1),
        'level_p10_p90': (sorted(lg['level'] for lg in logs)[len(logs) // 10],
                          sorted(lg['level'] for lg in logs)[len(logs) * 9 // 10]),
        'calms_per_min': round(statistics.mean(len(lg['calms']) for lg in logs) / mins, 2),
        'hits_per_min': round(statistics.mean(lg['hits'] for lg in logs) / mins, 2),
        'screens_per_min': round(statistics.mean(lg['screens'] for lg in logs) / mins, 1),
        'gifts': round(statistics.mean(lg['gifts'] for lg in logs), 1),
        'slow_screens': round(statistics.mean(lg['slow_screens'] for lg in logs), 1),
        'seconds_to_calm_by_tier': {t: round(statistics.median(v), 1) for t, v in sorted(by_tier.items())},
        'minutes_to_level': {lv: round(statistics.median(v), 1) for lv, v in sorted(lv_at.items())
                             if lv in (2, 3, 5, 6, 8, 10, 12, 15, 20) and len(v) * 2 >= len(logs)},
    }


def fit(bot_json, minutes=20, n=12):
    """Grid-search the careful player's guesses so the model matches the bots:
    calms, hits and screens a minute, and the minutes to level 10."""
    summary = json.load(open(bot_json))['summary']
    key = 'careful' if 'careful' in summary else next(k for k in summary if k.startswith('careful'))
    s = summary[key]
    build = key.split()[1] if ' ' in key else 'wand'   # the build the bots spent their points on
    target = (s['calms_per_min'], s['hits_per_min'], s['screens_per_min'],
              s['minutes_to_level'].get('10', s['minutes_to_level'].get(10)))
    best = None
    for align in (1.0, 2.0, 3.0, 4.5):
        for acc in (0.3, 0.45, 0.6, 0.75):
            for reach in (0.15, 0.25, 0.4):
                for walk in (3.0, 4.0, 6.0, 8.0):
                    for skip in (0.0, 0.15):
                        pl = Player(align=align, accuracy=acc, leap_reach=reach, walk=walk, skip=skip, dig=1.0)
                        rp = report(sessions(pl, build, minutes, n, 'maze'))
                        got = (rp['calms_per_min'], rp['hits_per_min'], rp['screens_per_min'],
                               rp['minutes_to_level'].get(10, minutes * 2))
                        err = sum(((g - t) / max(t, 0.3)) ** 2 for g, t in zip(got, target))
                        if best is None or err < best[0]:
                            best = (err, dict(align=align, accuracy=acc, leap_reach=reach,
                                              walk=walk, skip=skip, dig=1.0), got)
    return {'bots': key, 'target_from_bots': target, 'model': best[2], 'player': best[1],
            'error': round(best[0], 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=30)
    ap.add_argument('--n', type=int, default=200)
    ap.add_argument('--fit')
    ap.add_argument('--player', help='JSON of Player fields')
    ap.add_argument('--try', dest='trial', help='JSON of balance.py names to change, e.g. {"TIER_STEP": 5}')
    a = ap.parse_args()
    if a.trial:
        for k, v in json.loads(a.trial).items():
            setattr(B, k, v)
    if a.fit:
        print(json.dumps(fit(a.fit), indent=1))
        return
    pl = Player(**json.loads(a.player)) if a.player else CAREFUL
    for route in ('maze',):
        for build in BUILDS:
            rp = report(sessions(pl, build, a.minutes, a.n, route))
            print(f'{route:6s} {build:6s}', json.dumps(rp))
    for build in BUILDS:
        rp = report(sessions(RUSHER, build, a.minutes, a.n, 'maze'))
        print(f'rusher {build:6s}', json.dumps(rp))


if __name__ == '__main__':
    main()

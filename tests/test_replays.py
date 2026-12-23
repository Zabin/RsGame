"""
test_replays.py - the explorer's record, replay and rules (tools/explore.py).

    python3 tools/build.py && python3 tests/test_replays.py

1. A run that saves and loads states, played again from power-on with the same
   buttons, ends in exactly the same RAM (so every replay is exact).
2. Every rule in explore.Checks breaks when the game breaks it (a poke into RAM
   stands in for the bug), and a saved replay of that run breaks it again.
3. Every replay in tests/replays/ plays through: "fixed" ones must break no
   rule; "open" ones are bugs found and not fixed yet, listed as KNOWN.

Each check prints PASS or FAIL; the script exits non-zero if any fail.
"""
import glob
import json
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import explore as E  # noqa: E402

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  [{detail}]'))


def wram(mc):
    return bytes(mc.m[a] for a in range(0xC000, 0xE000))


# ------------------------------------------------------------ 1. exact replays
rng = random.Random(3)
mc = E.Machine(E.ROM)
E.boot(mc)
pol = E.Policy(rng)
for _ in range(1500):
    mc.set(pol.next(mc))
    mc.step()
snap = mc.snapshot()
for _ in range(700):                # a branch that is thrown away
    mc.set(pol.next(mc))
    mc.step()
mc.restore(snap)
for _ in range(1500):
    mc.set(pol.next(mc))
    mc.step()
want, masks, pokes = wram(mc), bytes(mc.masks), mc.pokes
mc.stop()
check('a restored run keeps only the frames on its own branch', len(masks) == 120 + 3000, len(masks))
data = {'masks': E.rle(masks), 'pokes': pokes}
_, again = E.replay(E, data, checks=False)
check('played again from power-on, the RAM is the same', wram(again) == want)
again.stop()

# ------------------------------------------------- 2. every rule can break
BREAKS = [
    ('carrots-not-bcd', 'wCarrotsLo', 0xAB),
    ('too-many-critters', 'wCritCount', 4),
    ('vblank-overrun', 'wJobLate', 1),
    ('bad-player', 'wPlayer', 3),
    ('bad-game-state', 'wGameState', 9),
    ('level-out-of-range', 'wLevel', 0),
    ('bad-weapon', 'wWeapon', 7),
]
tmp = tempfile.mkdtemp(prefix='bq-replays-')
for rule, name, value in BREAKS:
    mc = E.Machine(E.ROM)
    E.boot(mc)
    ck = E.Checks(mc)
    for _ in range(200):            # title, then Adventure
        mc.step()
    mc.set(E.BIT['right']); mc.step(); mc.step(); mc.set(0); mc.step()
    mc.set(E.BIT['start']); mc.step(); mc.step(); mc.set(0)
    for _ in range(60):
        mc.step()
    mc.poke(E.SYMS[name], value)
    broken = None
    for _ in range(4):
        mc.step()
        broken = ck.frame()
        if broken:
            break
    check(f'rule {rule} breaks when {name} = {value}', broken and broken['rule'] == rule, broken)
    if broken:
        path = os.path.join(tmp, rule + '.json')
        E.save_replay(path, E, bytes(mc.masks), mc.pokes, broken)
        b2, m2 = E.replay(E, json.load(open(path)))
        m2.stop()
        check(f'  ... and its replay breaks it again at the same frame',
              b2 and b2['rule'] == rule and b2['frame'] == broken['frame'], (b2, broken['frame']))
    mc.stop()

# a level that goes down without a new world
mc = E.Machine(E.ROM)
E.boot(mc)
ck = E.Checks(mc)
for _ in range(200):
    mc.step()
mc.set(E.BIT['right']); mc.step(); mc.step(); mc.set(0); mc.step()
mc.set(E.BIT['start']); mc.step(); mc.step(); mc.set(0)
for _ in range(60):
    mc.step()
    ck.frame()
mc.poke(E.SYMS['wLevel'], 5)
mc.step(); ck.frame()
mc.poke(E.SYMS['wLevel'], 4)
mc.step()
b = ck.frame()
check('rule level-went-down breaks when the level drops in play', b and b['rule'] == 'level-went-down', b)
mc.stop()

# shrinking keeps the rule and drops the buttons that did not matter
path = os.path.join(tmp, 'carrots-not-bcd.json')
if os.path.exists(path):
    data = json.load(open(path))
    small = E.shrink(E, data, budget=30, log=lambda *a: None)
    b, m = E.replay(E, small)
    m.stop()
    check('a shrunk replay still breaks the same rule', b and b['rule'] == 'carrots-not-bcd', b)

# -------------------------------------------------- 3. the saved replays
for path in sorted(glob.glob(os.path.join(ROOT, 'tests', 'replays', '*.json'))):
    data = json.load(open(path))
    b, m = E.replay(E, data)
    m.stop()
    name = os.path.basename(path)
    if data.get('status') == 'fixed':
        check(f'replay {name} ({data.get("rule")}) is fixed', b is None, b)
    else:
        print(f"KNOWN {name}: {data.get('rule')} " + (f"still breaks at frame {b['frame']}" if b else 'no longer breaks; mark it fixed'))

print(f'\n{sum(results)}/{len(results)} checks passed')
sys.exit(0 if all(results) else 1)

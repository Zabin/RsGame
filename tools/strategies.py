#!/usr/bin/env python3
"""Upgrade strategies: run the model (montecarlo.py) on every strategy in
STRATEGIES and gather the bot runs (playbot.py --json) into the data files of
the playtest dashboard, {rows, meta} JSON each.

Usage: strategies.py OUT_DIR BOT_JSON...
"""
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import montecarlo as M  # noqa: E402

CODE = open(__file__).read()
LABEL = {
    'puff-guard': 'PUFF, then GUARD', 'puff-speed': 'PUFF, then SPEED',
    'puff-even': 'PUFF, GUARD, SPEED in turn', 'fizz-guard': 'FIZZ, then GUARD',
    'fizz-speed': 'FIZZ, then SPEED', 'acorn-guard': 'ACORN, then GUARD',
    'acorn-speed': 'ACORN, then SPEED', 'guard-first': 'GUARD first, then PUFF',
    'speed-first': 'SPEED first, then PUFF', 'no-weapon': 'No weapon (GUARD, SPEED)',
}
ORDER = list(LABEL)


def level_at(level_at, seconds):
    return max(int(lv) for lv, t in level_at.items() if t <= seconds)


def write(out, name, rows, src):
    meta = [{'label': 'strategies.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
            {'label': 'Input', 'value': src}]
    json.dump({'rows': rows, 'meta': meta}, open(os.path.join(out, name + '.json'), 'w'))


def model(out, n=200):
    rows, curve = [], []
    for s in ORDER:
        for pl, who in ((M.CAREFUL, 'careful'), (M.RUSHER, 'rusher')):
            logs = M.sessions(pl, s, 120, n, 'maze')
            t10 = [lg['level_at'].get(10) for lg in logs]
            t20 = [lg['level_at'].get(20) for lg in logs]
            rows.append({
                'strategy': s, 'label': LABEL[s], 'player': who, 'runs': n,
                'level_20': round(statistics.mean(level_at(lg['level_at'], 1200) for lg in logs), 1),
                'level_60': round(statistics.mean(level_at(lg['level_at'], 3600) for lg in logs), 1),
                'minutes_to_10': round(statistics.median(t / 60 if t else 999 for t in t10), 1),
                'minutes_to_20': round(statistics.median(t / 60 if t else 999 for t in t20), 1),
                'carrots_lost_per_min': round(statistics.mean(lg['hits'] for lg in logs) / 120, 2),
                'shields_used_per_min': round(statistics.mean(lg['saves'] for lg in logs) / 120, 2),
                'calms_per_min': round(statistics.mean(len(lg['calms']) for lg in logs) / 120, 2),
            })
            if who == 'careful':
                for m in range(0, 121, 4):
                    curve.append({'strategy': s, 'label': LABEL[s], 'minute': m,
                                  'level': round(statistics.mean(level_at(lg['level_at'], m * 60) for lg in logs), 2)})
    src = f'tools/montecarlo.py model, {n} sessions of 120 minutes per strategy and player, through the world maze'
    write(out, 'model', rows, src)
    write(out, 'model_levels', curve, src)


def bots(out, files):
    logs = [lg for f in files for lg in json.load(open(f))['runs']]
    rows, curve = [], []
    for lg in logs:
        mins = lg['frames'] / 3600
        t10 = lg['level_at'].get('10', lg['level_at'].get(10))
        rows.append({
            'strategy': lg['build'], 'label': LABEL.get(lg['build'], lg['build']), 'player': lg['style'],
            'seed': f"{lg['seed']:04X}", 'minutes': round(mins), 'level': lg['level'],
            'minutes_to_10': round(t10 / 3600, 1) if t10 is not None else None,
            'calms_per_min': round(len(lg['calms']) / mins, 2),
            'carrots_lost_per_min': round(lg['hits'] / mins, 2),
            'shields_used_per_min': round(lg['bubble_saves'] / mins, 2),
            'screens_per_min': round(lg['screens'] / mins, 1),
            'screens_given_up': lg['gave_up'], 'crashed': bool(lg['crash']),
        })
    for s in ORDER:
        ls = [lg for lg in logs if lg['build'] == s and lg['style'] == 'careful']
        if not ls:
            continue
        for m in range(0, 21):
            lv = [max(int(k) for k, f in lg['level_at'].items() if f <= m * 3600) for lg in ls]
            curve.append({'strategy': s, 'label': LABEL[s], 'minute': m, 'level': round(statistics.mean(lv), 2)})
    src = 'tools/playbot.py on the real ROM (fresh-start), 20 minutes a run: ' + ', '.join(os.path.basename(f) for f in files)
    write(out, 'bots', rows, src)
    write(out, 'bot_levels', curve, src)


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    model(out)
    if len(sys.argv) > 2:
        bots(out, sys.argv[2:])

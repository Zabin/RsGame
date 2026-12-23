#!/usr/bin/env python3
"""Build docs/PLAYTEST.md, the playtest report, from saved results.

Inputs in docs/playtest/ (make them with the commands in the report):
  explore.json     tools/explore.py --out DIR      (DIR/report.json)
  styles.json      tools/playbot.py --json FILE    (careful, rusher, masher)
  strategies.json  tools/playbot.py --styles careful --build ORDERS --json FILE
  model.json       tools/strategies.py OUT         (OUT/model.json, the Monte Carlo model)

Writes docs/PLAYTEST.md and its charts (docs/playtest/*.png).

    python3 tools/playtest_report.py
"""
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
DATA = os.path.join(ROOT, 'docs', 'playtest')
OUT = os.path.join(ROOT, 'docs', 'PLAYTEST.md')
BIOMES = ('meadow', 'beach', 'forest', 'mountain', 'lake', 'village', 'cave', 'desert', 'castle')
COLOURS = [(226, 92, 140), (70, 130, 200), (80, 170, 90), (230, 150, 40), (140, 90, 200),
           (40, 170, 170), (200, 70, 60), (120, 120, 120), (170, 140, 60), (90, 90, 160)]


def load(name):
    p = os.path.join(DATA, name)
    return json.load(open(p)) if os.path.exists(p) else None


def line_chart(path, series, xlabel, ylabel, w=640, h=300):
    """series: [(label, [(x, y), ...])]. A plain PIL line chart, no extra packages."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    L, R, T, B = 50, w - 150, 15, h - 35
    xs = [x for _, pts in series for x, _ in pts] or [0, 1]
    ys = [y for _, pts in series for _, y in pts] or [0, 1]
    x0, x1, y1 = min(xs), max(xs) or 1, max(ys) or 1
    sx = lambda x: L + (x - x0) / ((x1 - x0) or 1) * (R - L)
    sy = lambda y: B - y / y1 * (B - T)
    d.line([(L, T), (L, B), (R, B)], fill=(90, 90, 90))
    for k in range(5):
        y = y1 * k / 4
        d.line([(L - 4, sy(y)), (R, sy(y))], fill=(230, 230, 230))
        d.text((5, sy(y) - 6), f'{y:.0f}', fill=(60, 60, 60))
    for k in range(5):
        x = x0 + (x1 - x0) * k / 4
        d.text((sx(x) - 10, B + 5), f'{x:.0f}', fill=(60, 60, 60))
    d.text((L, h - 15), xlabel, fill=(60, 60, 60))
    d.text((L + 5, T), ylabel, fill=(60, 60, 60))
    for i, (label, pts) in enumerate(series):
        c = COLOURS[i % len(COLOURS)]
        if len(pts) > 1:
            d.line([(sx(x), sy(y)) for x, y in pts], fill=c, width=2)
        d.rectangle([R + 12, T + 4 + i * 16, R + 22, T + 14 + i * 16], fill=c)
        d.text((R + 28, T + 3 + i * 16), label, fill=(40, 40, 40))
    im.save(path)
    return os.path.relpath(path, os.path.dirname(OUT))


def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    out += ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]
    return '\n'.join(out)


def per_min(lg, key):
    v = lg[key]
    return (len(v) if isinstance(v, list) else v) / (lg['frames'] / 3600)


def level_at(lg, minute):
    return max(int(k) for k, f in lg['level_at'].items() if f <= minute * 3600)


def main():
    md = ['# Bunny Quest playtest report', '',
          'Made by `python3 tools/playtest_report.py` from the results in `docs/playtest/`. '
          'How each tool works is in the README (Playtesting).', '']
    ex, st, sg, mo = load('explore.json'), load('styles.json'), load('strategies.json'), load('model.json')

    # ---------------------------------------------------------------- summary
    rules = []
    for d in (st, sg):
        for lg in (d or {}).get('runs', []):
            if lg.get('broken'):
                rules.append(lg['broken']['rule'])
            if lg.get('crash'):
                rules.append('crash')
    n_runs = sum(len((d or {}).get('runs', [])) for d in (st, sg))
    bot_min = sum(lg['frames'] for d in (st, sg) for lg in (d or {}).get('runs', [])) / 3600
    md += ['## At a glance', '']
    md += [f"- **Rules broken:** {len(rules) + len((ex or {}).get('broken', []))} "
           f"(every frame checked by `explore.Checks`)",
           f"- **Bot runs on the real ROM:** {n_runs}, {bot_min / 60:.1f} hours of play"]
    if sg:
        t20 = [lg['level_at'].get('20', lg['level_at'].get(20)) for lg in sg['runs']]
        reached = sorted(f / 3600 for f in t20 if f is not None)
        mins = max(lg['frames'] for lg in sg['runs']) / 3600
        if reached:
            md.append(f"- **Pace (careful bots):** level 20 after {reached[0]:.0f} to {reached[-1]:.0f} minutes "
                      f"in {len(reached)} of {len(t20)} runs; the rest were still short of it at {mins:.0f} minutes")
        else:
            md.append(f"- **Pace (careful bots):** no run reached level 20 in {mins:.0f} minutes")
    if mo:
        fast = [r['minutes_to_20'] for r in mo['rows'] if r['player'] == 'careful' and 'minutes_to_20' in r]
        if fast:
            md.append(f"- **Pace (model, careful):** level 20 after {min(fast):.0f} to {max(fast):.0f} minutes "
                      "(median of each order)")
    if ex:
        md.append(f"- **Explorer:** {ex['cells']} game situations, {ex['minutes_played'] / 60:.1f} hours of play "
                  f"in {ex['minutes_wall']:.0f} minutes")
    md.append('')

    # ---------------------------------------------------------------- explorer
    if ex:
        cov = ex['coverage']
        md += ['## Explorer: where play reached', '',
               '![Places the explorer reached](playtest/explore-sheet.png)', '']
        pts = [(t[2] / 3600, t[1]) for t in ex['timeline']]
        chart = line_chart(os.path.join(DATA, 'coverage.png'), [('situations', pts)],
                           'minutes of play', 'game situations found')
        md += [f'![Situations found against minutes of play]({chart})', '']
        missing_a = [BIOMES[b] for b in range(9) if b not in cov['biomes_adventure']]
        missing_c = [BIOMES[b] for b in range(9) if b not in cov['biomes_cuddle']]
        md += [table(['What', 'Reached'], [
            ['Screens', ', '.join(cov['screens_kinds'])],
            ['Adventure levels', f"{min(cov['levels_reached'])} to {max(cov['levels_reached'])}"],
            ['Adventure biomes', f"{len(cov['biomes_adventure'])} of 9" + (f" (not {', '.join(missing_a)})" if missing_a else '')],
            ['Cuddle biomes', f"{len(cov['biomes_cuddle'])} of 9" + (f" (not {', '.join(missing_c)})" if missing_c else '')],
            ['Rooms below burrows', f"{cov['underground_cells']} situations"],
            ['Dead ends of the world maze', f"{cov.get('dead_end_cells', cov.get('maze_cells', 0))} situations"],
            ['Weapons', ', '.join(('wand', 'PUFF', 'FIZZ', 'ACORN')[w] for w in cov['weapons_used'])],
            ['Players', ', '.join(str(p + 1) for p in cov['players'])],
        ]), '']
        if ex['broken']:
            md += ['Rules broken (replays in `tests/replays/`):', '']
            md += [f"- `{b['rule']}` at frame {b['frame']}: {b['detail']}" for b in ex['broken']]
        else:
            md += ['No rule broke.']
        md += ['', f"Build `{ex['rom_sha1'][:10]}`. "
               '`python3 tools/explore.py --minutes 30 --seed 7 --out /tmp/ex --sheet docs/playtest/explore-sheet.png`, '
               'then copy `/tmp/ex/report.json` to `docs/playtest/explore.json`.', '']

    # ---------------------------------------------------------------- styles
    if st:
        md += ['## Bots: three ways to play', '',
               'Careful lines up and shoots, hops leaps and spends points; rusher heads for the next screen; '
               'masher presses random buttons like a toddler.', '']
        rows = []
        order = ('careful', 'rusher', 'masher')
        for key, row in sorted(st['summary'].items(), key=lambda kv: order.index(kv[0].split()[0])):
            rows.append([key.split()[0], row['runs'], row['minutes_each'], row['level_mean'],
                         f"{row['level_range'][0]}-{row['level_range'][1]}", row['calms_per_min'],
                         row['hits_per_min'], row['screens_per_min'], row['stuck_screens'],
                         len(row['crashes']) + len(row.get('rules_broken', []))])
        md += [table(['Style', 'Runs', 'Minutes', 'Level', 'Range', 'Calms/min', 'Hits/min',
                      'Screens/min', 'Stuck screens', 'Broken'], rows), '']

    # ---------------------------------------------------------------- strategies
    if sg:
        md += ['## Bots: orders of spending points (careful player)', '']
        by = {}
        for lg in sg['runs']:
            by.setdefault(lg['build'], []).append(lg)
        import strategies as S
        rows, series = [], []
        for s in S.ORDER:
            ls = by.get(s)
            if not ls:
                continue
            mins = ls[0]['frames'] / 3600
            t20 = [lg['level_at'].get('20', lg['level_at'].get(20)) for lg in ls]
            t20 = ', '.join(f'{f / 3600:.0f}' if f is not None else '-' for f in t20)
            rows.append([S.LABEL[s], len(ls), round(statistics.mean(lg['level'] for lg in ls), 1), t20,
                         round(statistics.mean(per_min(lg, 'calms') for lg in ls), 1),
                         round(statistics.mean(per_min(lg, 'hits') for lg in ls), 2),
                         sum(lg['gave_up'] for lg in ls),
                         sum(1 for lg in ls if lg.get('broken') or lg.get('crash'))])
            series.append((S.LABEL[s][:18], [(m, statistics.mean(level_at(lg, m) for lg in ls))
                                              for m in range(0, int(mins) + 1)]))
        md += [table(['Order', 'Runs', f'Level at {mins:.0f} min', 'Minutes to 20 (each run)', 'Calms/min', 'Hits/min',
                      'Screens given up', 'Broken'], rows), '']
        chart = line_chart(os.path.join(DATA, 'levels.png'), series, 'minutes', 'level', w=760)
        md += [f'![Level by minute for each order]({chart})', '']

    # ---------------------------------------------------------------- model vs bots
    if mo and sg:
        import strategies as S
        model20 = {r['strategy']: r['level_20'] for r in mo['rows'] if r['player'] == 'careful'}
        by = {}
        for lg in sg['runs']:
            by.setdefault(lg['build'], []).append(lg)
        rows, gaps = [], []
        for s in S.ORDER:
            if s in by and s in model20:
                bot = statistics.mean(level_at(lg, 20) for lg in by[s])
                gaps.append(bot - model20[s])
                rows.append([S.LABEL[s], f'{bot:.1f}', model20[s], f'{bot - model20[s]:+.1f}'])
        if rows:
            md += ['## Model against the bots: level at 20 minutes (careful)', '']
            if abs(statistics.mean(gaps)) > 1.5:
                md += [f'The bots on this build level **{statistics.mean(gaps):+.1f}** levels away from the model '
                       'on average, so the model no longer matches the game. Refit it with '
                       '`python3 tools/montecarlo.py --fit docs/playtest/strategies.json` before trusting '
                       'its hour-long numbers.', '']
            big = [r[0] for r in rows if abs(float(r[3])) > 2.5]
            if big and abs(statistics.mean(gaps)) <= 1.5:
                md += [f"The model matches the bots to within {statistics.mean(abs(g) for g in gaps):.1f} levels "
                       f"on average. It still rates these orders low: {', '.join(big)}.", '']
            md += [table(['Order', 'Bots', 'Model', 'Gap'], rows), '']

    # ---------------------------------------------------------------- model
    if mo:
        md += ['## Monte Carlo model: two hours of play', '',
               '`tools/montecarlo.py` plays many sessions from `balance.py` with players fitted to the bots, '
               'walking through the world maze as the bots do. "Over 120" means half the sessions had not '
               'got there after two hours.', '']
        over = lambda v: 'over 120' if v is None or v > 120 else v
        rows = [[r['label'], r['player'], r['runs'], r['level_20'], r['level_60'], over(r['minutes_to_10']),
                 over(r.get('minutes_to_20')), r['carrots_lost_per_min']] for r in mo['rows']]
        md += [table(['Order', 'Player', 'Sessions', 'Level at 20 min', 'Level at 60 min',
                      'Minutes to 10', 'Minutes to 20', 'Carrots lost/min'], rows), '']

    open(OUT, 'w').write('\n'.join(md) + '\n')
    print('wrote', OUT)


if __name__ == '__main__':
    main()

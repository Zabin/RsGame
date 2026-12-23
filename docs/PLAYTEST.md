# Bunny Quest playtest report

Made by `python3 tools/playtest_report.py` from the results in `docs/playtest/`. How each tool works is in the README (Playtesting).

## At a glance

- **Rules broken:** 0 (every frame checked by `explore.Checks`)
- **Bot runs on the real ROM:** 58, 16.3 hours of play
- **Explorer:** 1345 game situations, 13.9 hours of play in 30 minutes

## Explorer: where play reached

![Places the explorer reached](playtest/explore-sheet.png)

![Situations found against minutes of play](playtest/coverage.png)

| What | Reached |
|---|---|
| Screens | album, map, play, title, tree |
| Adventure levels | 1 to 7 |
| Adventure biomes | 9 of 9 |
| Cuddle biomes | 9 of 9 |
| Rooms below burrows | 187 situations |
| Hedge mazes | 377 situations |
| Weapons | wand, PUFF, FIZZ, ACORN |
| Players | 1, 2, 3 |

No rule broke.

Build `98e2011d8f`. `python3 tools/explore.py --minutes 30 --seed 7 --out /tmp/ex --sheet docs/playtest/explore-sheet.png`, then copy `/tmp/ex/report.json` to `docs/playtest/explore.json`.

## Bots: three ways to play

Careful lines up and shoots, hops leaps and spends points; rusher heads for the next screen; masher presses random buttons like a toddler.

| Style | Runs | Minutes | Level | Range | Calms/min | Hits/min | Screens/min | Stuck screens | Broken |
|---|---|---|---|---|---|---|---|---|---|
| careful | 6 | 10.0 | 9.3 | 6-11 | 7.1 | 0.22 | 5.0 | 0 | 0 |
| rusher | 6 | 10.0 | 7.8 | 7-8 | 7.1 | 1.42 | 6.7 | 0 | 0 |
| masher | 6 | 10.0 | 1.3 | 1-2 | 0.58 | 0.6 | 14.5 | 6 | 0 |

## Bots: orders of spending points (careful player)

| Order | Runs | Level at 20 min | Calms/min | Hits/min | Screens given up | Broken |
|---|---|---|---|---|---|---|
| PUFF, then GUARD | 4 | 14.5 | 6.9 | 0.17 | 42 | 0 |
| PUFF, then SPEED | 4 | 18.5 | 11.5 | 0.3 | 17 | 0 |
| PUFF, GUARD, SPEED in turn | 4 | 15.8 | 8.5 | 0.19 | 36 | 0 |
| FIZZ, then GUARD | 4 | 14.8 | 7.1 | 0.2 | 32 | 0 |
| FIZZ, then SPEED | 4 | 16.8 | 9.8 | 0.38 | 17 | 0 |
| ACORN, then GUARD | 4 | 13.2 | 6.5 | 0.34 | 45 | 0 |
| ACORN, then SPEED | 4 | 15.8 | 9.1 | 0.6 | 30 | 0 |
| GUARD first, then PUFF | 4 | 11.8 | 5.8 | 0.19 | 31 | 0 |
| SPEED first, then PUFF | 4 | 17.2 | 9.9 | 0.38 | 11 | 0 |
| No weapon (GUARD, SPEED) | 4 | 13 | 6.7 | 0.35 | 17 | 0 |

![Level by minute for each order](playtest/levels.png)

## Model against the bots: level at 20 minutes (careful)

The model matches the bots to within 1.3 levels on average. It still rates these orders low: SPEED first, then PUFF.

| Order | Bots | Model | Gap |
|---|---|---|---|
| PUFF, then GUARD | 14.5 | 14.7 | -0.2 |
| PUFF, then SPEED | 18.5 | 16.1 | +2.4 |
| PUFF, GUARD, SPEED in turn | 15.8 | 15.8 | -0.1 |
| FIZZ, then GUARD | 14.5 | 13.3 | +1.2 |
| FIZZ, then SPEED | 16.8 | 14.4 | +2.3 |
| ACORN, then GUARD | 13.2 | 13.7 | -0.4 |
| ACORN, then SPEED | 15.8 | 14.8 | +0.9 |
| GUARD first, then PUFF | 11.8 | 12.0 | -0.2 |
| SPEED first, then PUFF | 17.2 | 13.3 | +3.9 |
| No weapon (GUARD, SPEED) | 13.0 | 12.1 | +0.9 |

## Monte Carlo model: an hour of play

`tools/montecarlo.py` plays many sessions from `balance.py` with players fitted to the bots.

| Order | Player | Sessions | Level at 20 min | Level at 60 min | Minutes to 10 | Carrots lost/min |
|---|---|---|---|---|---|---|
| PUFF, then GUARD | careful | 200 | 14.7 | 20 | 8.8 | 0.11 |
| PUFF, then GUARD | rusher | 200 | 6.7 | 12.0 | 38.0 | 15.44 |
| PUFF, then SPEED | careful | 200 | 16.1 | 20 | 7.6 | 0.39 |
| PUFF, then SPEED | rusher | 200 | 7.2 | 13.6 | 30.5 | 22.44 |
| PUFF, GUARD, SPEED in turn | careful | 200 | 15.8 | 20 | 8.4 | 0.09 |
| PUFF, GUARD, SPEED in turn | rusher | 200 | 6.9 | 13.3 | 33.0 | 18.72 |
| FIZZ, then GUARD | careful | 200 | 13.3 | 20 | 10.5 | 0.06 |
| FIZZ, then GUARD | rusher | 200 | 6.4 | 11.6 | 41.2 | 8.8 |
| FIZZ, then SPEED | careful | 200 | 14.4 | 20 | 9.2 | 0.25 |
| FIZZ, then SPEED | rusher | 200 | 6.7 | 13.0 | 33.8 | 14.06 |
| ACORN, then GUARD | careful | 200 | 13.7 | 20 | 9.9 | 0.05 |
| ACORN, then GUARD | rusher | 200 | 6.5 | 11.8 | 39.9 | 7.84 |
| ACORN, then SPEED | careful | 200 | 14.8 | 20 | 8.8 | 0.21 |
| ACORN, then SPEED | rusher | 200 | 6.9 | 13.0 | 33.0 | 12.7 |
| GUARD first, then PUFF | careful | 200 | 12.0 | 20 | 13.6 | 0.03 |
| GUARD first, then PUFF | rusher | 200 | 6.0 | 11.5 | 43.8 | 6.79 |
| SPEED first, then PUFF | careful | 200 | 13.3 | 20 | 11.8 | 0.35 |
| SPEED first, then PUFF | rusher | 200 | 6.8 | 12.1 | 38.4 | 19.05 |
| No weapon (GUARD, SPEED) | careful | 200 | 12.1 | 19.6 | 12.2 | 0.03 |
| No weapon (GUARD, SPEED) | rusher | 200 | 6.3 | 11.7 | 40.2 | 12.04 |


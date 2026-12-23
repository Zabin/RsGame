# Bunny Quest playtest report

Made by `python3 tools/playtest_report.py` from the results in `docs/playtest/`. How each tool works is in the README (Playtesting).

## At a glance

- **Rules broken:** 0 (every frame checked by `explore.Checks`)
- **Bot runs on the real ROM:** 28, 23.0 hours of play
- **Pace (careful bots):** level 20 after 64 to 114 minutes in 9 of 10 runs; the rest were still short of it at 120 minutes
- **Pace (model, careful):** level 20 after 65 to 95 minutes (median of each order)
- **Explorer:** 859 game situations, 13.0 hours of play in 30 minutes

## Explorer: where play reached

![Places the explorer reached](playtest/explore-sheet.png)

![Situations found against minutes of play](playtest/coverage.png)

| What | Reached |
|---|---|
| Screens | album, map, play, title, tree |
| Adventure levels | 1 to 3 |
| Adventure biomes | 8 of 9 (not beach) |
| Cuddle biomes | 9 of 9 |
| Rooms below burrows | 67 situations |
| Dead ends of the world maze | 137 situations |
| Weapons | wand, PUFF, FIZZ, ACORN |
| Players | 1, 2, 3 |

No rule broke.

Build `9d0969df31`. `python3 tools/explore.py --minutes 30 --seed 7 --out /tmp/ex --sheet docs/playtest/explore-sheet.png`, then copy `/tmp/ex/report.json` to `docs/playtest/explore.json`.

## Bots: three ways to play

Careful lines up and shoots, hops leaps and spends points; rusher heads for the next screen; masher presses random buttons like a toddler.

| Style | Runs | Minutes | Level | Range | Calms/min | Hits/min | Screens/min | Stuck screens | Broken |
|---|---|---|---|---|---|---|---|---|---|
| careful | 6 | 10.0 | 5.3 | 4-6 | 9.98 | 0.18 | 7.4 | 0 | 0 |
| rusher | 6 | 10.0 | 4.2 | 3-5 | 9.52 | 0.65 | 8.9 | 0 | 0 |
| masher | 6 | 10.0 | 1 | 1-1 | 0.4 | 0.18 | 4.6 | 13 | 0 |

## Bots: orders of spending points (careful player)

| Order | Runs | Level at 120 min | Minutes to 20 (each run) | Calms/min | Hits/min | Screens given up | Broken |
|---|---|---|---|---|---|---|---|
| PUFF, then GUARD | 1 | 20 | 97 | 11.1 | 0.02 | 29 | 0 |
| PUFF, then SPEED | 1 | 20 | 83 | 15.1 | 0.11 | 5 | 0 |
| PUFF, GUARD, SPEED in turn | 1 | 20 | 80 | 13.9 | 0.02 | 11 | 0 |
| FIZZ, then GUARD | 1 | 18 | - | 11.8 | 0.07 | 19 | 0 |
| FIZZ, then SPEED | 1 | 20 | 85 | 11.8 | 0.12 | 11 | 0 |
| ACORN, then GUARD | 1 | 20 | 97 | 10.4 | 0.02 | 40 | 0 |
| ACORN, then SPEED | 1 | 20 | 82 | 12.3 | 0.08 | 33 | 0 |
| GUARD first, then PUFF | 1 | 20 | 114 | 11.9 | 0.07 | 14 | 0 |
| SPEED first, then PUFF | 1 | 20 | 64 | 14.2 | 0.07 | 3 | 0 |
| No weapon (GUARD, SPEED) | 1 | 20 | 110 | 7.5 | 0.06 | 10 | 0 |

![Level by minute for each order](playtest/levels.png)

## Model against the bots: level at 20 minutes (careful)

| Order | Bots | Model | Gap |
|---|---|---|---|
| PUFF, then GUARD | 9.0 | 8.0 | +1.0 |
| PUFF, then SPEED | 10.0 | 9.1 | +0.9 |
| PUFF, GUARD, SPEED in turn | 8.0 | 8.5 | -0.5 |
| FIZZ, then GUARD | 9.0 | 7.7 | +1.3 |
| FIZZ, then SPEED | 8.0 | 8.5 | -0.5 |
| ACORN, then GUARD | 8.0 | 7.6 | +0.4 |
| ACORN, then SPEED | 9.0 | 8.5 | +0.5 |
| GUARD first, then PUFF | 8.0 | 7.2 | +0.8 |
| SPEED first, then PUFF | 9.0 | 8.5 | +0.5 |
| No weapon (GUARD, SPEED) | 8.0 | 8.1 | -0.1 |

## Monte Carlo model: two hours of play

`tools/montecarlo.py` plays many sessions from `balance.py` with players fitted to the bots, walking through the world maze as the bots do. "Over 120" means half the sessions had not got there after two hours.

| Order | Player | Sessions | Level at 20 min | Level at 60 min | Minutes to 10 | Minutes to 20 | Carrots lost/min |
|---|---|---|---|---|---|---|---|
| PUFF, then GUARD | careful | 200 | 8.0 | 15.5 | 26.1 | 79.8 | 0.04 |
| PUFF, then GUARD | rusher | 200 | 3.2 | 6.8 | 102.1 | over 120 | 13.67 |
| PUFF, then SPEED | careful | 200 | 9.1 | 18.4 | 21.0 | 65.3 | 0.21 |
| PUFF, then SPEED | rusher | 200 | 3.2 | 7.3 | 83.5 | over 120 | 17.94 |
| PUFF, GUARD, SPEED in turn | careful | 200 | 8.5 | 17.9 | 23.4 | 67.5 | 0.02 |
| PUFF, GUARD, SPEED in turn | rusher | 200 | 3.2 | 7.1 | 88.5 | over 120 | 14.34 |
| FIZZ, then GUARD | careful | 200 | 7.7 | 14.5 | 28.2 | 89.7 | 0.03 |
| FIZZ, then GUARD | rusher | 200 | 3.2 | 6.6 | 107.4 | over 120 | 7.27 |
| FIZZ, then SPEED | careful | 200 | 8.5 | 17.0 | 23.3 | 74.0 | 0.15 |
| FIZZ, then SPEED | rusher | 200 | 3.2 | 7.0 | 88.0 | over 120 | 10.79 |
| ACORN, then GUARD | careful | 200 | 7.6 | 14.7 | 28.9 | 88.6 | 0.02 |
| ACORN, then GUARD | rusher | 200 | 3.2 | 6.6 | 106.8 | over 120 | 6.03 |
| ACORN, then SPEED | careful | 200 | 8.5 | 17.2 | 23.1 | 71.8 | 0.1 |
| ACORN, then SPEED | rusher | 200 | 3.2 | 7.0 | 87.8 | over 120 | 9.29 |
| GUARD first, then PUFF | careful | 200 | 7.2 | 14.2 | 32.1 | 87.3 | 0.01 |
| GUARD first, then PUFF | rusher | 200 | 3.1 | 6.3 | 113.1 | over 120 | 5.28 |
| SPEED first, then PUFF | careful | 200 | 8.5 | 17.2 | 24.2 | 71.5 | 0.18 |
| SPEED first, then PUFF | rusher | 200 | 3.4 | 7.4 | 92.3 | over 120 | 13.85 |
| No weapon (GUARD, SPEED) | careful | 200 | 8.1 | 15.1 | 25.6 | 95.2 | 0.01 |
| No weapon (GUARD, SPEED) | rusher | 200 | 3.1 | 6.8 | 99.4 | over 120 | 8.29 |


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

The bots on this build level **+5.1** levels away from the model on average, so the model no longer matches the game. Refit it with `python3 tools/montecarlo.py --fit docs/playtest/strategies.json` before trusting its hour-long numbers.

| Order | Bots | Model | Gap |
|---|---|---|---|
| PUFF, then GUARD | 14.5 | 10.0 | +4.5 |
| PUFF, then SPEED | 18.5 | 11.5 | +7.0 |
| PUFF, GUARD, SPEED in turn | 15.8 | 10.9 | +4.8 |
| FIZZ, then GUARD | 14.5 | 9.3 | +5.2 |
| FIZZ, then SPEED | 16.8 | 10.5 | +6.2 |
| ACORN, then GUARD | 13.2 | 9.5 | +3.8 |
| ACORN, then SPEED | 15.8 | 10.8 | +4.9 |
| GUARD first, then PUFF | 11.8 | 8.5 | +3.2 |
| SPEED first, then PUFF | 17.2 | 9.5 | +7.8 |
| No weapon (GUARD, SPEED) | 13.0 | 9.2 | +3.8 |

## Monte Carlo model: an hour of play

`tools/montecarlo.py` plays many sessions from `balance.py` with players fitted to the bots.

| Order | Player | Sessions | Level at 20 min | Level at 60 min | Minutes to 10 | Carrots lost/min |
|---|---|---|---|---|---|---|
| PUFF, then GUARD | careful | 200 | 10.0 | 18.4 | 18.3 | 1.0 |
| PUFF, then GUARD | rusher | 200 | 6.7 | 12.0 | 38.0 | 15.45 |
| PUFF, then SPEED | careful | 200 | 11.5 | 19.3 | 14.9 | 1.8 |
| PUFF, then SPEED | rusher | 200 | 7.2 | 13.6 | 30.5 | 22.44 |
| PUFF, GUARD, SPEED in turn | careful | 200 | 10.9 | 19.1 | 16.4 | 0.87 |
| PUFF, GUARD, SPEED in turn | rusher | 200 | 6.9 | 13.3 | 33.0 | 18.73 |
| FIZZ, then GUARD | careful | 200 | 9.3 | 17.0 | 20.8 | 0.37 |
| FIZZ, then GUARD | rusher | 200 | 6.4 | 11.6 | 41.2 | 8.8 |
| FIZZ, then SPEED | careful | 200 | 10.5 | 18.2 | 17.1 | 1.07 |
| FIZZ, then SPEED | rusher | 200 | 6.7 | 13.0 | 33.8 | 14.06 |
| ACORN, then GUARD | careful | 200 | 9.5 | 17.3 | 20.3 | 0.32 |
| ACORN, then GUARD | rusher | 200 | 6.5 | 11.8 | 39.9 | 7.84 |
| ACORN, then SPEED | careful | 200 | 10.8 | 18.7 | 16.5 | 0.94 |
| ACORN, then SPEED | rusher | 200 | 6.9 | 13.0 | 33.0 | 12.7 |
| GUARD first, then PUFF | careful | 200 | 8.5 | 17.1 | 24.7 | 0.36 |
| GUARD first, then PUFF | rusher | 200 | 6.0 | 11.5 | 43.8 | 6.79 |
| SPEED first, then PUFF | careful | 200 | 9.5 | 18.5 | 20.2 | 1.53 |
| SPEED first, then PUFF | rusher | 200 | 6.8 | 12.1 | 38.4 | 19.05 |
| No weapon (GUARD, SPEED) | careful | 200 | 9.2 | 16.0 | 21.2 | 0.26 |
| No weapon (GUARD, SPEED) | rusher | 200 | 6.3 | 11.7 | 40.2 | 12.04 |


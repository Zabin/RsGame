# Bunny Quest

A Game Boy Color game for a toddler and a parent. A bunny hops through an
endless world made from a seed, picking up one carrot on every screen, to
a little tune that the seed writes for each of nine biomes: meadow, beach,
forest, mountain, lake, village, cave, desert and castle. Each screen has a
critter or two that belong there: a chick, crab, hedgehog, goat, frog, cat,
bat, tortoise or mouse.

There are two ways to play, picked on the title screen:

- **Cuddle (the heart):** for a toddler. Critters wander about and giggle
  with a heart when the bunny bumps them, then follow it in a line and hop when
  it hops. Some hide behind a bush and play peekaboo. Hopping on flowers, shells
  and the like plays the tune, note by note. Nothing can hurt the bunny.
- **Adventure (the star):** for a parent. A little top-down shooter: blow
  soap bubbles at critters until they calm down and become friends. A
  critter that sees the bunny stops, shows "!", then leaps; hop over it or
  step aside. A hit only knocks the bunny back and drops a carrot to pick up
  again. No game over. Calming critters earns stars and levels, levels earn
  points for a skill tree whose WEAPON branch picks how the bunny plays: a
  close dandelion burst (PUFF), a fast wobbly soda spray (FIZZ) or a slow,
  far, strong acorn (ACORN). Balloons drop a gift of stars. Calmed critters follow the bunny in a
  line. The world itself is a maze: walls of bushes, rocks or barrels close
  some sides of a screen, so the way on has to be found, and the map
  (Select) shows the walls. Critters get tougher, and pay more stars, the
  further the bunny goes from home. Every dead end of the maze has a burrow:
  hop on it to go down to a dim room with three tougher critters and a
  treasure (a golden carrot, a pearl shell, a crown...) worth 5 carrots and
  some stars, then hop on the hole again to come back up. A careful player
  reaches the top level, 20, in an hour or more. Each biome hides its own
  treasure, kept in an album (Select on the map); find all nine and the bunny
  turns golden.

![Adventure's world maze: a meadow screen walled east and south, a castle dead end with a burrow, and the Select map with the walls drawn](docs/screens/world-maze.png)

*Adventure's world maze (Dec 23, 2026): a meadow screen walled off to the east and south, a castle dead end with its burrow (top left), and the map, where thick lines are walls and the dark holes are burrows.*

This is a rebuild from scratch. The old version, with its docs pipeline and
skills, is in the git history: the last commit that has it is `cfbbe55`.

The home screen of every world has a family garden, shared by all three players:
each has their own flower, and every 10 carrots they pick makes it grow.

When a spot in your garden comes into full bloom there is a party on your next visit home,
and the critters hop along. Bring home every treasure, every ribbon and 8 full blooms, and
your bunny wears a crown for good. In Cuddle the 8 full blooms are enough.
Every new bloom, and every treasure, also leaves a gift box of carrots at home for each of
the other two players. At night the music becomes a lullaby.

In Adventure each kind of critter has its own habit. Crabs only go sideways, goats leap
further, frogs leap twice, cats creep up first, mice run away and then turn, and bats fly
over obstacles. A hedgehog curls up after a leap and a tortoise's shell stops shots from the
front, so wait or go round. Eight or more screens from home, some rooms below hold a sleepy
giant: calm it and it falls asleep and leaves a ribbon in the album.

Calm every critter in a room below a burrow and one of them comes to visit the garden
for good. A day lasts about 4 minutes, then dusk, 2 minutes of night and dawn. At
night critters doze in Cuddle, and in Adventure they notice you from less far away.

## Play

| Button | What it does |
|---|---|
| D-pad | Walk. Walk off any edge and the world scrolls to the next screen. A strip of different ground along an edge means another biome lies that way |
| A | Hop |
| B | Hop in Cuddle mode. In Adventure, hold to blow bubbles the way the d-pad last pointed |
| Start while playing (Adventure) | The skill tree: the d-pad picks a skill, A learns it, B goes back |
| **In Cuddle** | A small child can't wander off: see [Little hands](#little-hands) for the longer presses that replace the ones below |
| Up / Down on the title | Pick one of three players: one to three dots, each with their own ear colour, world and progress |
| Left / Right on the title | Pick Cuddle (heart) or Adventure (star); a player can swap at any time and keep everything |
| Start (or A/B) on the title | Play. A saved world carries on, in its mode |
| Select while playing | The map of the 9x7 screens around the bunny, coloured by biome, with the best carrot count. In Adventure it also shows burrows, with a star on those whose treasure your album lacks. Any button but Start goes back |
| Select on the map (Adventure) | The treasure album: which of the nine biomes' treasures are found. Any button goes back |
| Hold Start for 2 seconds on the map | Save and go back to the title, to swap player or mode |
| Hold Select for 4 seconds on the title | A new world (new seed) for the picked player. The bunny shivers; let go to cancel. The old world is only replaced once you play the new one |

### Little hands

In Cuddle the ways out of the game need a grown-up. Adventure keeps the quick buttons above.

| To do this | In Cuddle |
|---|---|
| Open the map | Hold Select, and nothing else, for 1.5 seconds |
| Close the map | Any button but Start and Select, or wait 10 seconds |
| Go back to the title | On the map, hold Start and Select together for 2 seconds |
| Change player or mode on the title, from a saved Cuddle world | Hold the direction for a second; the bunny shivers |
| Make a new world, from a saved Cuddle world | Hold Select, then Start too, for 4 seconds |

The game saves by itself on every new screen and every carrot, twice over, so
switching off half way through a save is safe. The title
shows the best carrot count, which a new world keeps.
Load `BunnyQuest.gbc` in any Game Boy or Game Boy Color emulator, or on a
flash cart. It also runs in grey on the original Game Boy.

## Build and test

Only Python 3 is needed to build. The tests need PyBoy.

```
python3 tools/build.py          # BunnyQuest.gbc and BunnyQuest.sym.json
pip install pyboy
python3 tests/test_game.py      # plays the ROM headlessly and checks it
```

In Adventure the top line shows the carrots, the level star and level, the
weapon in use (P, F or A and its rank; blank for the plain wand), the shield
bubbles and, blinking, "+" and the number of skill points waiting for the tree.

## Playtesting

![Places the explorer reached at level 3: a meadow, a village, a desert, a castle and a forest, the skill tree, the treasure album and the map with the world maze's walls](docs/playtest/explore-sheet.png)

*What `tools/explore.py` reached in 30 minutes (about 13 hours of play, Dec 23, 2026), with the slower pace and the world maze: Adventure levels 1 to 3 in 8 of 9 biomes, 137 dead ends and 67 places in rooms below burrows, all weapons, the tree, the album and the map, with no rules broken. `--sheet FILE.png` saves a picture like this one.*

**[Playtest report](docs/PLAYTEST.md):** the explorer's coverage, the three bot styles, ten orders of spending points on the real ROM (two hours each), and the Monte Carlo model's two hours of play, with charts. On the Dec 23 build careful bots reach level 20 after 64 to 114 minutes, depending on the order they spend points in (FIZZ then GUARD was still at level 18 after two hours), and the model, refitted to them, says 65 to 95.

```
python3 tools/playbot.py --minutes 20 --seeds 8   # bots play the real ROM
python3 tools/montecarlo.py                       # a quick model of many sessions
python3 tools/explore.py --minutes 30             # save-state explorer: goes deep, checks every frame
python3 tests/test_replays.py                     # replays exact, every rule can break, saved replays
```

Every frame the bots and the explorer play goes through the rules in
`tools/explore.py` (`Checks`). A run that breaks one is saved as a replay (the
buttons of every frame from power-on), shrunk, and can be played again with
`python3 tools/explore.py --replay FILE`. Keep a found bug's replay in
`tests/replays/` and set its `status` to `fixed` once it is fixed.

## How it is made

The game is written in Game Boy assembly (`src/*.asm`, RGBDS-style syntax)
and built by a small assembler in plain Python (`tools/asm.py`), so there is
nothing to install. `tools/art.py` holds the pictures as text and
`tools/worldref.py` is the world and music generator in Python, which the
tests hold the Game Boy code to. See `CLAUDE.md` for the layout and
`docs/DESIGN.md` for the design and the plan.

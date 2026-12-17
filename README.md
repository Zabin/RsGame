# Bunny Quest

A Game Boy Color game for a toddler and a parent. A bunny hops through an
endless world made from a seed, picking up one carrot on every screen, to
a little tune that the seed writes for each of nine biomes: meadow, beach,
forest, mountain, lake, village, cave, desert and castle. Each screen has a
critter or two that belong there: a chick, crab, hedgehog, goat, frog, cat,
bat, tortoise or mouse.

There are two ways to play, picked on the title screen:

- **Cuddle (the heart):** for a toddler. Critters wander about and giggle
  with a heart when the bunny bumps them. Nothing can hurt the bunny.
- **Adventure (the star):** for a parent. A critter that sees the bunny stops,
  shows "!", then leaps. Hop over it or boop it so it tumbles. A hit only
  knocks the bunny back and drops a carrot to pick up again. No game over.

This branch (`fresh-start`) is a rebuild from scratch. The old version, its
docs pipeline and its skills are still on `main`.

## Play

| Button | What it does |
|---|---|
| D-pad | Walk. Walk off any edge and the world scrolls to the next screen. A strip of different ground along an edge means another biome lies that way |
| A | Hop |
| B | Hop in Cuddle mode, boop in Adventure mode |
| Left / Right on the title | Pick Cuddle (heart) or Adventure (star) |
| Start (or A/B) on the title | Play. A saved world carries on, in its mode |
| Select while playing | The map of the 9x7 screens around the bunny, coloured by biome, with the best carrot count. Any button goes back |
| Hold Select for 2 seconds on the title | A new world (new seed) |

The game saves by itself on every new screen and every carrot. The title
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

## How it is made

The game is written in Game Boy assembly (`src/*.asm`, RGBDS-style syntax)
and built by a small assembler in plain Python (`tools/asm.py`), so there is
nothing to install. `tools/art.py` holds the pictures as text and
`tools/worldref.py` is the world and music generator in Python, which the
tests hold the Game Boy code to. See `CLAUDE.md` for the layout and
`docs/DESIGN.md` for the design and the plan.

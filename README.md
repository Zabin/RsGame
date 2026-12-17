# Bunny Quest

A Game Boy Color game for a toddler and a parent. A bunny hops through an
endless world made from a seed, picking up one carrot on every screen, to
a little tune that the seed writes for each biome. Nothing can hurt the
bunny and there is no way to lose.

This branch (`fresh-start`) is a rebuild from scratch. The old version, its
docs pipeline and its skills are still on `main`.

## Play

| Button | What it does |
|---|---|
| D-pad | Walk. Walk off any edge to the next screen |
| A or B | Hop |
| Start (or A/B) on the title | Play. A saved world carries on |
| Hold Select for 2 seconds on the title | A new world (new seed) |

The game saves by itself on every new screen and every carrot.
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

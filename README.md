# Bunny Quest

**A Game Boy Color game for a toddler and a parent to share.** Version 1.0.

A bunny hops through an endless world made from a seed, picking up one carrot on
every screen, to a little tune that the seed writes for each of nine biomes.
Nobody loses: there is no game over in either way to play.

| ![Cuddle mode: the bunny bumps three chicks, a heart floats up, and they follow it around a meadow](docs/img/cuddle.gif) | ![Adventure mode: the bunny blows soda bubbles at goats on mountain screens until they follow as friends](docs/img/adventure.gif) |
|:---:|:---:|
| **Cuddle**, for a toddler | **Adventure**, for a parent |

## Get the game

Download [`BunnyQuest.gbc`](BunnyQuest.gbc) (32 KB) and open it in any Game Boy or Game Boy
Color emulator, or put it on a flash cart (MBC1 with 8 KB of battery-backed save memory). It also runs in
grey on the original Game Boy.

It has been tested in the PyBoy emulator, not yet on a real Game Boy.

**Playing with a small child?** Pick their player and Cuddle on the title before handing the
game over. In Cuddle the ways out of the game need [a grown-up's hands](#little-hands).

## Two ways to play

| ![The title screen: three dots for the players, a heart for Cuddle and a star for Adventure](docs/img/title.png) | ![A mountain screen in shades of grey](docs/img/grey.png) |
|:---:|:---:|
| Left and Right pick the heart or the star, no reading needed | The same game on an original Game Boy |

### Cuddle (the heart)

- Critters wander about. Bump one and it giggles with a heart, then follows the bunny in a
  line and hops when it hops.
- Some hide behind a bush and play peekaboo.
- Hopping on flowers, shells and the like plays the tune, note by note.
- Nothing can hurt the bunny.

### Adventure (the star)

A little top-down shooter. Blow soap bubbles at critters until they calm down and become
friends. A critter that sees the bunny stops, shows "!", then leaps: hop over it or step
aside. A hit only knocks the bunny back and drops a carrot to pick up again.

| ![The skill tree with its three branches: weapon, guard and speed](docs/img/tree.png) | ![A forest screen of the world maze, walled off with boulders along the top and bottom](docs/img/maze.png) |
|:---:|:---:|
| Calming critters earns stars and levels, and levels earn points for **the skill tree** | The world is **a maze**: walls of bushes, rocks or barrels close some sides of a screen, so the way on has to be found |
| ![A room under a burrow with three crabs and a pearl shell](docs/img/room.png) | ![A giant frog in a room below, with a lily treasure in the corner](docs/img/giant.png) |
| Every dead end of the maze has a **burrow**: hop on it to go down to a room with tougher critters and a treasure | Eight or more screens from home, some rooms hold a **sleepy giant**. Calm it and it leaves a ribbon |
| ![The map: coloured squares for biomes, thick lines for the maze's walls, dark spots for burrows, a star on some of them](docs/img/map.png) | ![The album with five of nine treasures and two ribbons](docs/img/album.png) |
| **The map** shows the maze's walls and the burrows, with a star on those whose treasure you still need | **The album** keeps each biome's treasure and ribbon. Find all nine treasures and the bunny turns golden |

- **Weapons.** The WEAPON branch picks how the bunny plays: a close dandelion burst (PUFF),
  a fast wobbly soda spray (FIZZ) or a slow, far, strong acorn (ACORN).
- **Balloons** drop a gift of stars.
- **An hour or more to the top.** A careful player reaches level 20, the top, in an hour or more.
- **Further is harder.** Critters get tougher, and pay more stars, the further the bunny
  goes from home.
- **Every critter has its own habit.** Crabs only go sideways, goats leap further, frogs leap
  twice, cats creep up first, mice run away and then turn, and bats fly over obstacles. A
  hedgehog curls up after a leap and a tortoise's shell stops shots from the front, so wait
  or go round.

## Nine biomes

| ![A meadow with trees, flowering bushes and chicks](docs/img/biome-meadow.png) | ![A beach with palms, pools, shells and a crab](docs/img/biome-beach.png) | ![A forest with firs, boulders, toadstools and hedgehogs](docs/img/biome-forest.png) |
|:---:|:---:|:---:|
| **Meadow**, home of a chick | **Beach**, home of a crab | **Forest**, home of a hedgehog |
| ![Grey mountains with snowy peaks and goats](docs/img/biome-mountain.png) | ![A lake shore with ponds, reeds and frogs](docs/img/biome-lake.png) | ![A village with houses, fences and cats](docs/img/biome-village.png) |
| **Mountain**, home of a goat | **Lake**, home of a frog | **Village**, home of a cat |
| ![A dark cave with crystals and bats](docs/img/biome-cave.png) | ![A desert with cacti, red rocks and tortoises](docs/img/biome-desert.png) | ![A castle with towers, barrels, red rugs and mice](docs/img/biome-castle.png) |
| **Cave**, home of a bat | **Desert**, home of a tortoise | **Castle**, home of a mouse |

A day lasts about 4 minutes, then dusk, 2 minutes of night and dawn. At night the music
becomes a lullaby and critters doze in Cuddle; in Adventure they notice you from less far away.

## A home to share

| ![A party at home: garden flowers, visiting critters, stars, and a golden bunny with a crown](docs/img/party.png) | ![A meadow at night with two sleeping chicks](docs/img/night.png) |
|:---:|:---:|
| A party in the garden, for a golden bunny with a crown | Night, with chicks fast asleep |

Three players each have their own world, ear colour and progress, and share one garden on the
home screen.

- **The garden.** Each player has their own flower, and every 10 carrots they pick makes it grow.
- **Visitors.** Calm every critter in a room below a burrow and one of them comes to visit for good.
- **Parties.** When a spot in your garden comes into full bloom there is a party on your next
  visit home, and the critters hop along.
- **Gifts.** Every new bloom, and every treasure, leaves a gift box of carrots at home for each
  of the other two players.
- **The crown.** Bring home every treasure, every ribbon and 8 full blooms, and your bunny
  wears a crown for good. In Cuddle the 8 full blooms are enough.

## Controls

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
| Select while playing | The map of the 9x7 screens around the bunny, coloured by biome, with the best carrot count. In Adventure it also shows the maze's walls as thick lines and the burrows, with a star on those whose treasure your album lacks. Any button but Start goes back |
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

In Adventure the bottom line shows the carrots, the level star and level, the
weapon in use (P, F or A and its rank; blank for the plain wand), the shield
bubbles and, blinking, "+" and the number of skill points waiting for the tree.

## Build and test

Only Python 3 is needed to build. The tests need PyBoy.

```
python3 tools/build.py          # BunnyQuest.gbc and BunnyQuest.sym.json
pip install pyboy
python3 tests/test_game.py      # plays the ROM headlessly and checks it
python3 tools/shots.py          # takes the pictures on this page again (needs pillow too)
```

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
tests hold the Game Boy code to. `tools/shots.py` takes the pictures on this page.
See `CLAUDE.md` for the layout and
`docs/DESIGN.md` for the design and the plan.

This is a rebuild from scratch. The old version, with its docs pipeline and
skills, is in the git history: the last commit that has it is `cfbbe55`.

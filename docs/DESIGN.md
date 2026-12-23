# Bunny Quest: design

A game a toddler and a parent can share. The toddler wanders, hops and
finds carrots; the parent can switch on a gentle adventure with critters.

## Kept from the first Bunny Quest
- Seeded procedural world; one carrot per screen.
- Nine biomes (meadow, beach, forest, mountain, lake, village, cave,
  desert, castle), each with its own blocks, palettes, critter and tune.
- A seeded tune per biome.
- Infinite mode only (the world is 256x256 screens and wraps around).

## Taken from Ember Deep
- Each screen is rebuilt from the seed on entry; only the seed and a
  little state are saved.
- Every screen is guaranteed passable (here by the ring-and-cross layout).
- Foes warn before they act (stop, rock, "!"), then act; knockback and a
  short blink after a hit (for Adventure mode).
- Built in phases, starting from a playable slice, with a host-side
  reference and tests for the generator.

## Two ways to play
- **Cuddle mode (toddler):** no fighting, nothing can hurt the bunny, any
  button does something nice (A and B both hop). Critters are friendly: bump
  one and it giggles, hops and a heart floats up.
- **Adventure mode (parent):** a top-down shooter with one hero, the bunny.
  A critter that sees the bunny (within 40 pixels) stops and shows a
  blinking "!" for 40 frames, then leaps at where the bunny was. A hops over
  it, B blows soap bubbles the way the d-pad points (8 directions). Enough
  bubbles calm a critter: it giggles, a heart floats up and it wanders off as
  a friend. Calming critters earns stars, stars earn levels, levels earn
  skill points for the skill tree. A hit only knocks the bunny back, makes
  it blink, and drops a carrot to pick up again. No game over.
- The mode is picked on the title with Left/Right (a heart and a star, so no
  reading is needed) and saved with the world.

## Phases
1. **Slice (done):** title with seed, endless world in 3 biomes, smooth
   walking with collision, hop, one carrot per screen with a counter, a
   seeded melody and bass per biome, auto-save, new world by holding Select.
2. **Critters and modes (done):** mode choice on the title (two big pictures,
   no reading needed); one or two critters per screen from the seed (chick,
   crab, hedgehog); friendly critters in Cuddle mode; telegraphed critters,
   boop, knockback and dropped carrots in Adventure mode.
3. **More biomes (done):** mountain, lake, village, cave, desert and castle,
   each with four kinds of block, its own palettes, a critter (goat, frog,
   cat, bat, tortoise, mouse) and a scale and tempo for its tune. Only the
   current biome's tiles sit in video memory; they are copied in on entry.
4. **Map and best score (done):** Select shows a map of the 9x7 screens
   around the bunny, coloured by biome; a best carrot count on the title and
   the map, kept across new worlds; walking into a screen of the same biome
   scrolls smoothly (4 pixels a frame, drawn a few blocks per VBlank). Into a
   different biome the screen still changes at once, since its tiles and
   colours have to be loaded with the LCD off.
5. **Biome borders (done):** an edge that leads into another biome shows a
   strip of that biome's ground along it, so the player can see the change
   coming. Each biome keeps all four of its colour sets.
6. **Weapons and the skill tree (Adventure only):**
   - *Research.* Contra's weapon pickups (a gift changes the gun; the same one
     again makes it stronger), Vampire Survivors-style stacking, Zelda II's
     chosen stat order, and Diablo 2's tree: rows that open at set levels,
     a point needed in the skill above, one point per level, ranks per
     skill, synergies, and more skills than points so a build means
     something. Only the mechanics are used; names and art are new.
   - *One hero.* David chose one class, shooter focused, so there is no class
     pick: the bunny's build is the choice.
   - *Danger grows with distance.* The world is cut into rings of 5 screens
     around home; each ring out gives critters more bubbles to calm and
     shorter rests, and pays more stars. Staying near home stays gentle.
   - *Weapons* are a play style, chosen in the tree (David asked for weapon
     types there, like a short-range shotgun, an inaccurate rapid fire and a
     slow, accurate long shot). The WEAPON branch is always open and holds
     three weapons, three ranks each; the plain bubble WAND is where every
     bunny starts. PUFF (dandelion) blows a short, wide burst: 3 seeds, then
     5, then 5 that calm twice as much. FIZZ (soda) sprays fast drops that
     wobble, so about a third go a little off line; each rank sprays faster
     and a little further. ACORN
     fires one slow, far, strong shot that also flies faster; rank 3 goes
     through critters. A on a new weapon learns it and puts it in use; A on
     a learnt weapon switches to it for free (a mark shows the one in use);
     A on the weapon in use learns its next rank. Points spent on a weapon
     you then set down stay spent, like a D2 skill you stop using.
   - *Balloons* still rise on one screen in four. Popping one now drops a
     gift of stars (3 near home up to 12 far out). Weapons moved into the
     tree, so a gift that changed the weapon would have fought the build;
     stars still make the balloon worth chasing.
   - *Skill tree* (Start in Adventure): three branches of three skills, three
     ranks each, 20 levels, so a full game fills about two thirds of it.
     WEAPON: PUFF, FIZZ, ACORN (above). GUARD: BUBBLE (a shield bubble that
     takes a hit, one per rank), MEND (shields come back sooner), THORNS (a
     critter that lands on the bunny gets calmed a bit and goes dizzy).
     SPEED: ZOOM (walk faster), BIG HOP (longer hops), MAGNET (carrots and
     gifts drift in). In GUARD and SPEED the second row opens at level 3,
     the third at level 6, each with a point in the skill above.
   - *Friends stay friends.* A screen where every critter was calmed keeps
     them calm when the bunny comes back (the last 8 such screens), so
     stars come from exploring, not from walking back and forth.
   - *Playtesting.* `tools/playbot.py` plays the real ROM with bots (careful,
     rusher, masher) and `tools/montecarlo.py` models thousands of sessions
     from `tools/balance.py`, fitted to the bots. Every number lives in
     `balance.py`.
   - *What the playtests changed.* Round 1 (8 seeds, 20 minutes each): a
     careful bot hit level 20 in 17 minutes, so levels came far too fast,
     and it was hit about once a minute, mostly because bubbles fell short.
     The bots also found they could walk back and forth over an edge for
     endless stars, which is why friends stay friends. The fixes: more stars
     per level (9 at first, 183 for the last), fewer stars per calm, rings of
     5 screens instead of 4, and bubbles that fly further (about 84 pixels)
     and catch a critter from a little further off. Round 2 on the same
     seeds: careful bots reach level 10 or 11 in 20 minutes (the model puts
     level 20 at one to two hours), are hit about once in 20 minutes, and
     give up on half as many screens. A bot that never dodges is hit about
     7 times a minute, down from 12. A masher (random buttons, like a
     toddler) played 20 minutes on every seed and the game never crashed.
   - *Round 3, weapon styles* (8 seeds, 20 minutes, each bot spending
     its first points on one weapon). Careful bots: ACORN level 12, calming
     8 critters a minute and hit about once in 8 minutes; FIZZ level 11,
     7 a minute, hit about once in 2.5 minutes; PUFF level 11, 5.6 a minute,
     hit about once in 7 minutes but giving up on more screens, since it
     has to walk up to critters that wander; the plain WAND only reaches
     level 8. The model agrees on the order of risk: up close (PUFF, FIZZ)
     levels a little faster but takes two to three times the hits of ACORN.
     Rushers are hit 10 to 13 times a minute whatever they carry, and a
     masher played every seed without a crash. PUFF and FIZZ were made a
     little slower to fire after the first model run, and PUFF's burst a
     little longer after the bots.
   - *Round 4, upgrade orders* (`tools/strategies.py`: 10 orders of
     spending points, 20 minutes, plus the model over an hour). In the
     first round FIZZ fell behind (level 9 to 10 against 12), because half
     its drops turned off line, so bots had to stand inside a leap's reach.
     FIZZ now turns about a third of its drops and they fly a little
     further, and bots stand back with it when half their shots still land
     from out of a leap's reach. With 8 careful runs per order: PUFF spread
     evenly with GUARD and SPEED reaches level 12.8, PUFF then SPEED 12.6,
     FIZZ then SPEED 12.1, ACORN then GUARD 11.9 losing almost no carrots;
     GUARD first (9.8) and no weapon points (9.0) are slowest. For a rusher,
     GUARD's bubbles matter most: SPEED first loses about 11 carrots a
     minute against 1 to 5 for weapon-first orders. The model counts THORNS
     during a fight but rates standing back a little low; MAGNET isn't
     modelled.
7. **Polish, friends and mazes (done, Adventure unless noted):**
   - *Skill tree.* Each skill has a little picture; a locked row says "LV3"
     or "LV6" in place of its pips; the line under the effect says what the
     next rank gives ("NEXT 5 SEEDS").
   - *Points sign.* The HUD blinks "+" and the number of points waiting
     until they are spent. (The "P3" that was there before is the weapon,
     PUFF rank 3, not points.)
   - *Main menu.* The bunny hops between the two pictures when the mode
     changes, the background turns pink for Cuddle and mint for Adventure,
     and a line shows the saved bunny's level and weapon ("LV04 FIZZ").
   - *Calming feels better.* A calmed critter squishes, a ring of six stars
     bursts out, and each weapon has its own happy sound.
   - *A line of friends.* Calmed critters follow the bunny in a line, each a
     little behind the one before, and join it again when the bunny comes
     back to their screen. Purely for show: they never fight.
   - *Hedge mazes (replaced Dec 23 by the world maze, round I).* About one Adventure screen in five (more in the forest,
     village and castle, fewer on the beach and lake) is a 7x5 maze of
     hedges or blocks with six rooms, a gate at the top and bottom, and the
     carrot in one of the rooms. Shots stop at the walls, so a critter in a
     maze has to be found, not shot from outside. The home screen is never
     a maze and Cuddle never has them. A gift that pops over a wall lands on
     the top row.
   - *Round 5 playtest.* The bots first got stuck in mazes (they shot at
     hedges and walked into walls on the way out), and with ZOOM they could
     slip back over the edge they came in by. They now walk round walls,
     only shoot with a clear line, find the way to the exit, and leave a
     screen after 45 seconds. With those bots the game before and after this
     round were played side by side (10 orders, 4 careful and 2 rusher runs
     each, 20 minutes): careful bots reach level 12.3 against 12.9 and level
     10 after 13 minutes in both; rushers, who charge in, slow down most in
     mazes (level 11.4 against 13.2, 7 calms a minute against 10) and are hit
     a little less. No run crashed or got stuck, and a masher played 4 x 20
     minutes without a crash. (The new bots move better, so these numbers
     are not comparable with round 4's.)
8. **Underground (built Dec 18):** a burrow on some Adventure screens
   leads to one room below, with harder critters and a bigger reward. One
   mechanic for every biome, each with its own treasure:

   | Biome | Below | Treasure |
   |---|---|---|
   | Meadow | rabbit warren | golden carrot |
   | Beach | tide-pool grotto | pearl shell |
   | Forest | root hollow | acorn hoard |
   | Mountain | crystal mine | crystal |
   | Lake | grotto behind a waterfall | lily-pad pearl |
   | Village | cosy cellar | jam jar |
   | Cave | glow-worm deep | glow stone |
   | Desert | sand-buried ruin | old coin |
   | Castle | dungeon vault | crown |

   - *Getting in.* A burrow (a dark hole) on about 1 Adventure screen in 10
     (8.5% in the reference), never home, never a maze screen, from its own
     seed salt, on an inner walkable block that is not the carrot's. Hop (A)
     on it to go down; the same hole in the room's corner brings the bunny
     back onto the burrow. Cuddle has no burrows.
   - *The room.* A ring of walls, six pillars with an arm each (right or
     down, from the seed), a few decorations, the way up in one corner and
     the treasure in the opposite one. The biome's own blocks and palettes,
     dimmed to three quarters (no new palettes). The tests walk 3000 rooms:
     everything inside can be reached. No edge leads out; the way up is the
     only door.
   - *The risk.* Three critters, two tiers tougher than the screen above
     (so more hits to calm, shorter rests and more stars each), starting at
     least 3 blocks from the way up. Every leap still comes after a "!"
     warning, a hit still only drops one carrot, and there is no game over.
     No gift balloon below. Calming them all is remembered apart from the
     screens above (`wDeep`, last 8 rooms).
   - *The reward.* The treasure gives 5 carrots and three star gifts' worth
     of stars at the room's tier, plays a fanfare and saves. Once it is
     taken, that burrow is closed (`wDug`, last 8). Left out on purpose: the
     loose carrots in the plan. A carrot that comes back on every visit
     could be farmed by going up and down, so the treasure is the one prize.
   - *Saving.* Nothing new in the save block. A save made below records the
     burrow's spot above, so a reloaded game starts above, on the burrow.
   - *Cost.* About 1 KB of ROM (10,726 bytes still free). The third critter
     is drawn with objects 120-131 and the burrow with 132-139.
   - *Round 6 playtest.* The careful bot now goes down each burrow it finds,
     fights, takes the treasure and comes back up. The game before and
     after (10 orders, 4 careful and 2 rusher runs each, 20 minutes; the
     bot reads each ROM's own symbols): careful bots went down 279 times and
     took 236 treasures (20 burrows they gave up on, boxed in against an
     edge row where the bot is clumsy, not a player). They reach level 14.8
     against 13.2, level 10 after 10.7 minutes against 12.4, and end with
     122 carrots against 105. Hits rise from 0.35 to 0.47 a minute, almost
     half of them in rooms: about one carrot lost per two rooms, against 5
     for a treasure. Rushers never hop down, and their runs came out the
     same as before to the screen, so the world above is unchanged. No run
     crashed or got stuck; two masher runs of 20 minutes found nothing.
     If rooms should feel riskier, DEEP_TIERS or a shorter rest below are
     the knobs.
9. **Treasure album (built Dec 22, Adventure):** a reason to seek out every
   biome.
   - *The album.* Select on the map turns the page to nine places, one per
     biome, each a "?" until the treasure from one of that biome's rooms is
     taken. The names under them say where to look. Any button goes back.
     In Cuddle, Select on the map still just goes back.
   - *The reward.* The ninth treasure plays a longer fanfare and turns the
     bunny golden for the rest of that world, on the title and in Cuddle too,
     so the toddler gets the golden bunny as well. It changes nothing about
     how the bunny plays. (On an original Game Boy there is no gold, only
     the album.)
   - *Within reach.* In 25 worlds checked with the reference, all nine
     treasures lie within 7 to 17 screens of home, usually about 10.
   - *Saving.* Nine bytes more ("BQ6!"). Older saves load with an empty
     album; treasures taken before it existed don't count. A new world
     empties it, like the level.
   - *Cost.* About 600 bytes of ROM (10.1 KB still free).

## Plan: three players and ten features (all built)

Sizes are guesses; together about 6 KB of the 10.1 KB free. Build in this
order, one pull request per round, tests green after each.

### Round A: three players, and passing the game (built Dec 22)
- **Three players.** Three save files, one each. A player is a world plus
  everything grown in it, and is not tied to a mode: any player can play Cuddle
  or Adventure, switch at any time, and keep the same world, carrots, level and
  album. Each player's last mode is remembered.
- **Picking.** On the title, Up/Down picks the player and Left/Right the mode.
  Each has their own ear colour (pink, blue, green) and one, two or three dots,
  so no reading is needed and it works in grey. A golden bunny keeps its ears.
  The game starts on whoever played last.
- **1. Pass the game.** Hold Start on the map for 2 seconds: save and go to the
  title. (A tap of Start there does nothing any more; the other buttons still
  close the map.) Works in both modes, also from a room below.
- **New world** wipes only the picked player's world, never another's. With
  more to lose, the hold goes from 2 to 4 seconds, the bunny shivers while it
  runs, and letting go cancels. The old world is only replaced once the new one
  is played; looking at another player first brings it back.
- **Save layout** (8 KB of save RAM, about 0.7 KB used):

  | Where | What |
  |---|---|
  | $A000, $A100, $A200 | players 1-3: magic "BQ7!", data, checksum (about 160 bytes each) |
  | $A300 | family: last player, garden friends, checksum |
  | $A400-$A7FF | a second copy of all four |

  Write the second copy, then the first: switching off mid-save, which toddlers do,
  loses at most the last save. Load the first copy if its checksum is right,
  else the second, else that player is new.
- **Older saves.** A "BQ4!"-"BQ6!" save sits at $A000 and becomes player 1;
  players 2 and 3 start new.
- **Save these as well:** `wDug`, `wFriends`, `wDeep` with their counts (54
  bytes). They are lost at power-off today; once a swap is one button away,
  going to the title and back would reopen burrows and make critters pay stars
  again. Loading a player must also replace every list `NewWorld` clears.
- **Reserve now** for the later rounds, so the format changes once: carrots
  ever picked (2 bytes), nine giant ribbons, 16 spare.

### Round B: little things for both (built Dec 22)
- **2. Family garden.** The home screen of every world shows one garden, shared
  by the three players. Each has their own flower shape (daisy, tulip,
  sunflower) and 8 spots; every 10 carrots a spot goes from sprout to flower to
  bloom. It counts carrots ever picked, not carrots held, and a dropped carrot
  picked up again doesn't count. A new world keeps it. Flowers are ground the
  bunny can walk on, so nothing gets walled in.
- **6. Follow me (Cuddle).** A bumped critter giggles, then joins the line
  behind the bunny until it leaves the screen (`CR_FOLLOW`, `TrailTick`).
- **8. Treasure map (Adventure).** The map marks the burrows on its 9x7
  screens; ones in a biome missing from the album blink. A closed one has no mark.

### Round C: toddler delights (built Dec 22)
- **5. Singing flowers (Cuddle).** Landing a hop on a decoration plays the next
  note of `wMelody` as a sound effect.
- **7. Peekaboo (Cuddle).** On about 1 screen in 6 a critter hides behind an
  obstacle with its ears showing. Walk up and it pops out giggling with a
  heart. Placed from its own seed salt, in `worldref.py` too.

### Round D: a living world (built Dec 22)
- **3. Friends come to visit.** Calming every critter in a biome's room sends
  one to the family garden for good. Up to three visit at a time (sprite
  palettes 2, 6 and 7), changing on each visit home, in place of the home
  screen's own critters. In Cuddle they giggle and follow; in Adventure they
  are already friends.
- **4. Day and night.** About 4 minutes of day, a dusk, 2 of night, a dawn; it
  starts in the day. In Cuddle critters doze at night and wake with a heart; in
  Adventure they notice the bunny from less far away. Colours are worked out in
  game logic and written a few palettes per VBlank, never during a scroll.
  Rooms below keep their own dim. On an original Game Boy only the critters
  change.

### Round E: a deeper Adventure (built Dec 22)
- **9. Critter habits.** One per biome: chick hops about, crab scuttles
  sideways, hedgehog curls up after a leap, goat leaps further, frog leaps
  twice, cat creeps closer first, bat flies over walls, tortoise blocks shots
  from the front, mouse runs away then turns. Always "!" before the first leap;
  the frog's second leap goes the same way, so one step aside dodges both.
- **10. Sleepy giants.** Some rooms 8 or more screens out hold one 32x32
  critter instead of three. It is slow, warns for longer, and has six times a
  critter's hit points (every bubble of a wide burst hits it); then it falls asleep and leaves a ribbon on that
  biome's place in the album. A hit still drops one carrot. No game over.

### Limits to plan around
- Tiles 140-191 are the only big free block (52). Garden (28) and visitors (24)
  fill it exactly on the home screen; a giant's frames take it in its room. So
  it is loaded per screen, and home is always redrawn, never scrolled into.
- All eight sprite palettes are taken: visitors borrow the treasure's and the
  burrow's, as home has neither.
- Cuddle keeps its rule of no shots, no danger, B hops, Start does nothing in
  play. Features 5-7 only add to it.

### How each round is checked
- **A:** three players with different worlds, modes and levels survive
  power-off and swapping; a new world leaves the other two byte for byte the
  same; a broken first copy loads the second; old saves become player 1; going
  to the title and back earns nothing; button mashing never wipes a player.
- **B-D:** placement against `worldref.py`; garden never blocks a path; notes
  match the melody; palette writes stay inside VBlank; the grey Game Boy.
- **E:** every first leap follows a warning; playbots before and after, with
  careful bots staying near today's 0.5 hits a minute.

### Round F: reasons to come home (built Dec 22)
- **Parties.** A new full bloom in the garden, all 8 blooms, or all nine ribbons give a
  fanfare and bursts of stars at home. The album counts ribbons too.
- **Lullabies.** At night, and beside a sleeping giant, the tune plays slower and softer.
- **Gifts.** A treasure or a new bloom leaves the other two players a box of 3 carrots.

### Round G: the crown (built Dec 22)
- A full treasure album gives a party on every visit home too, and critters hop at parties.
- **The grand finale.** Every treasure, every ribbon and all 8 blooms: the bunny wears a
  little crown, on every screen. It stays when a new world empties the album, as a
  trophy; the golden fur still goes with the album.
- In Cuddle, which has no treasures or ribbons, the 8 blooms alone earn it (David's choice).

### Round H: little hands (built Dec 22)
David asked that a small child can't leave the Cuddle game by accident. The map takes a
long press and shuts by itself, the way out takes two buttons held together, and on the
title a saved Cuddle world takes a long press to change mode or player and two buttons to
replace. A, B and Start on the title still play at once, so the child can always get back in.
Adventure keeps its quick buttons.

### Release 1.0 (Dec 23)
Everything planned here is built. Known limits, for whoever carries on:
- Tested in PyBoy, by scripts and bots; not yet on a real Game Boy or by a small child.
- A line on the screen shows only its first 10 sprites, so in a crowd the stars of a party
  may drop out. The crown sits early in the table so that it doesn't.
- `tools/montecarlo.py` doesn't model critter habits.
- Opening the map can take about a third of a second while it makes up to four blocks of the world maze.
- About 5.5 KB of the ROM is free.

### Decisions made without David (Dec 22, at David's request)
- **The album resets with a new world.** As David chose before: each world is its own hunt.
  Ribbons go with it. The garden, visitors, gifts and best count stay.
- **The lullaby is the biome's own tune, slowed,** not a new one: the singing flowers
  still match it, and it costs almost no space.
- **Parties are only a look,** so Cuddle gets them too and nobody has to replay for stars.
- **Gifts can't be farmed:** a bloom is sent once even after a new world, and at most 7 wait.

### Round I: the world maze and a slower pace (built Dec 23)
David said the hedge mazes inside one screen missed what he meant: the maze should be the
world map itself, as in the old procgen version on main (ADR-0012: a spanning tree of
screens with some loops braided back in, closed edges shown, treasure at dead ends). Of the
four questions put to him, he took the suggested answer to each ("Use your picks"):
- **The hedge mazes inside screens are gone.**
- **Adventure only.** Cuddle stays open everywhere, so a small child can't get stuck.
- **Blocks of 8x8 screens.** Each block is its own seeded maze: a recursive backtracker
  (as in ADR-0012) from a random screen, then each wall it left closed inside the block is
  opened again with chance 48/256, for loops. One or two gaps a side join each block to the
  next. This avoids the old endless mode's Binary Tree, which made long straight corridors
  to the north and west. About 1.6 sides of a screen are closed on average.
- **Burrows on dead ends.** Every dead end but home (about 1 screen in 14) has one.
A closed side is a wall of the biome's obstacle along that edge, and the pocket cells beside
it are cleared, so nothing is shut in and every open side can be walked out of (3000 screens
checked). The map draws the walls as thick lines between squares.

Then David asked to slow the pace so a careful player takes an hour or more to reach level
20 ("Slow it to an hour or more"); before, the model and the bots had careful players there
in about 30 to 45 minutes, mostly thanks to the treasures. Changes:
- **A treasure gives one star gift's worth of stars, not three** (still 5 carrots).
- **Each level takes more stars:** 1.35 times the old step plus 5 a level, at most 255
  (a byte). Level 20 now needs 2776 stars in all, against 1503 before.
The bots on the real ROM are the judge here, as they find their way through the maze and
take every burrow: see the round I playtest in docs/PLAYTEST.md. The model is refitted to
them. With 4 stars a level more instead of 5, the fastest bot (SPEED first) still got
there in 56 minutes, so 5 it is.
- *Round I playtest (Dec 23).* One careful bot run of two hours per order of spending
  points: level 20 after 64 (SPEED first) to 114 minutes (GUARD first); FIZZ then GUARD was
  at level 18 after two hours. Level 10 comes after 18 to 29 minutes. Each run went down
  19 to 37 burrows, no run crashed, got stuck or broke a rule, and hits stayed rare (0.02 to
  0.12 carrots a minute). Before the slowdown the same bots took 38 to 75 minutes. The
  model, refitted to these runs (careful player: align 1.5 s, accuracy 0.6, walk 4.5 s,
  skip 0.15), says 65 to 95 minutes, within about a level of the bots at 20 minutes.
  Rushers, who never go down a burrow and fight less, are much slower: about level 7 at an
  hour in the model, and level 3 to 5 after 10 minutes on the ROM.


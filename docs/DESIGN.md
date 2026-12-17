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
   - *Weapons* come from balloons: one screen in four has a balloon rising
     from the bottom while its carrot is still there. Pop it and it drops a
     gift box with a letter: S spread (3 then 5 bubbles), R rapid (faster,
     then quicker bubbles, then bubbles that go through), H homing (bubbles
     that curve toward a critter, more of them each level). The same gift
     levels the weapon up to 3; another one switches and remembers each
     weapon's level. The plain bubble wand is always the fallback.
   - *Skill tree* (Start in Adventure): three branches of three skills, three
     ranks each, 20 levels, so a full game fills about two thirds of it.
     POWER: BIG SEED (+1 calm per bubble), QUICK PAW (blow faster), PIERCE
     (bubbles go through and fly further). GUARD: BUBBLE (a shield bubble
     that takes a hit, one per rank), MEND (shields come back sooner),
     THORNS (a critter that lands on the bunny gets calmed a bit and goes
     dizzy; BIG SEED adds to it). SPEED: ZOOM (walk faster), BIG HOP (longer
     hops), MAGNET (carrots and gifts drift in). The second row opens at
     level 3, the third at level 6, each with a point in the skill above.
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

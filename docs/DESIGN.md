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
- **Adventure mode (parent):** a critter that sees the bunny (within 40
  pixels) stops and shows a blinking "!" for 40 frames, then leaps at where
  the bunny was. A hops over it, B boops it and it tumbles upside down for
  two seconds. A hit only knocks the bunny back, makes it blink, and drops a
  carrot to pick up again once the blinking stops. No game over.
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

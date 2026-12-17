# Bunny Quest: design

A game a toddler and a parent can share. The toddler wanders, hops and
finds carrots; the parent can switch on a gentle adventure with critters.

## Kept from the first Bunny Quest
- Seeded procedural world; one carrot per screen.
- Biomes (meadow, beach, forest now; mountain, lake, village, cave,
  desert, castle later), each with its own blocks and palettes.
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
  button does something nice. Critters (later) are friendly: bump one and it
  giggles and hearts float up.
- **Adventure mode (parent):** critters warn, then hop at the bunny. A boop
  (A) sends them tumbling. A hit only knocks the bunny back and drops a
  carrot to pick up again. No game over.

## Phases
1. **Slice (done):** title with seed, endless world in 3 biomes, smooth
   walking with collision, hop, one carrot per screen with a counter, a
   seeded melody and bass per biome, auto-save, new world by holding Select.
2. **Critters and modes:** mode choice on the title (two big pictures, no
   reading needed); friendly critters in Cuddle mode; telegraphed critters,
   boop, knockback and dropped carrots in Adventure mode.
3. **More biomes:** the other six, with their own art, palettes and scales.
4. **Map and best score:** a map of nearby screens, a best carrot count, and
   smooth screen scrolling instead of the blink.

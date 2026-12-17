; ram.asm - every variable in work RAM and high RAM.

SECTION "Shadow OAM", WRAM0[$C000]
ShadowOAM:      ds 160          ; copied to the screen's sprite table each frame

SECTION "Variables", WRAM0[$C100]
wIsCGB:         ds 1            ; $11 on a Game Boy Color
wFrame:         ds 1            ; counts up every frame
wJoyHeld:       ds 1
wJoyPressed:    ds 1            ; buttons that went down this frame
wGameState:     ds 1            ; STATE_TITLE or STATE_PLAY
wHasSave:       ds 1
wSelectHold:    ds 1            ; frames Select has been held on the title
wSeedDirty:     ds 1            ; title: redraw the seed in the next VBlank
wHudDirty:      ds 1            ; play: redraw the carrot count in the next VBlank

; ---- the save block: everything from here to wSaveEnd goes to battery RAM
wSaveStart:
wSeedHi:        ds 1
wSeedLo:        ds 1
wRegionX:       ds 1            ; which screen of the world we are on
wRegionY:       ds 1
wPlayerX:       ds 1            ; top-left of the bunny, in pixels (0-144)
wPlayerY:       ds 1            ; (0-112)
wCarrotsHi:     ds 1            ; carrots collected, 4 BCD digits
wCarrotsLo:     ds 1
wRingCount:     ds 1            ; screens whose carrot is gone (last 16)
wRingIdx:       ds 1
wRing:          ds 32           ; (x, y) pairs
wSaveEnd:

; ---- the current screen
wRngHi:         ds 1
wRngLo:         ds 1
wBiome:         ds 1
wCells:         ds 80           ; 10x8 blocks: 0 ground, 1 decoration, 2-3 obstacle
wCarrotCell:    ds 1
wCarrotHere:    ds 1
wCarrotX:       ds 1
wCarrotY:       ds 1

; ---- the bunny
wFacing:        ds 1            ; 0 right, 1 left
wAnim:          ds 1            ; walk animation counter
wMoving:        ds 1
wHop:           ds 1            ; frames left in a hop

; ---- sound
wMelody:        ds 32           ; semitone per step, or $FF for a rest
wMusBiome:      ds 1            ; the biome the melody belongs to ($FF = none)
wMusPos:        ds 1
wMusTimer:      ds 1
wSfxPtrLo:      ds 1
wSfxPtrHi:      ds 1            ; 0 = no sound effect playing
wSfxTimer:      ds 1

; ---- scratch
wTmp:           ds 4

SECTION "HRAM", HRAM[$FF8A]
hVBlank:        ds 1            ; set by the VBlank interrupt

DEF STATE_TITLE EQU 0
DEF STATE_PLAY  EQU 1
DEF SAVE_SIZE   EQU wSaveEnd - wSaveStart

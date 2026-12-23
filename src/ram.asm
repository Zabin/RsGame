; ram.asm - every variable in work RAM and high RAM.

DEF TRAIL_LEN EQU 64            ; steps of the bunny's trail kept (a power of 2)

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
wSeedDirty:     ds 1            ; title: redraw the player's lines over the next 2 VBlanks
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
wMode:          ds 1            ; MODE_CUDDLE or MODE_ADVENTURE
wBestHi:        ds 1            ; the most carrots ever held, 4 BCD digits,
wBestLo:        ds 1            ; kept when a new world is made
; a "BQ4!" save ends here; the rest starts at 0
wOldSaveEnd:
; Adventure growth (kept with the world, reset by a new world)
wLevel:         ds 1            ; 1-MAX_LEVEL
wXP:            ds 1            ; stars toward the next level
wPoints:        ds 1            ; skill points not spent yet
wRanks:         ds 9            ; the skill tree, branch * 3 + tier, 0-3 each
wWeapon:        ds 1            ; in use: 0 wand, 1 PUFF, 2 FIZZ, 3 ACORN
wWeapLv:        ds 4            ; unused (kept so saves line up)
; a "BQ5!" save ends here
wSave5End:
wTreasures:     ds 9            ; the treasure album: 1 for each biome's treasure found
; a "BQ6!" save ends here
wSave6End:
wDugCount:      ds 1            ; rooms whose treasure is taken (last 8): their
wDugIdx:        ds 1            ; burrows are closed
wDug:           ds 16           ; (x, y) pairs
wDeepCount:     ds 1            ; rooms where every critter was calmed (last 8)
wDeepIdx:       ds 1
wDeep:          ds 16
wFriendCount:   ds 1            ; screens where every critter was calmed (last 8):
wFriendIdx:     ds 1            ; their critters stay friends when you come back
wFriends:       ds 16           ; (x, y) pairs
wRibbons:       ds 9            ; 1 for each biome whose sleepy giant was calmed
wSpare:         ds 15           ; reserved, always 0
; a new world resets everything from wLevel to here
wGrowthEnd:
wPartied:       ds 1            ; full blooms in the garden already celebrated (0-8);
                                ; bit 7: this player has the crown
wPickedHi:      ds 1            ; carrots ever picked (not dropped ones picked up again),
wPickedLo:      ds 1            ; 4 BCD digits, stops at 9999; kept when a new world is made
wSaveEnd:

; ---- the family block: shared by the three players, saved on its own
wFamStart:
wPlayer:        ds 1            ; who is playing, 0-2
wGuests:        ds 9            ; bit 0: this biome's critter visits the family garden;
                                ; in the first three also bits 1-3: gifts waiting for player 0-2
wPickedAll:     ds 6            ; each player's wPickedHi, wPickedLo, for the garden
wFamEnd:
wSum:           ds 2            ; the checksum of the block being saved
wParty:         ds 1            ; home: a party goes on for this many more frames x 2
wIsHome:        ds 1            ; this is screen (0, 0), where the family garden is
wOldHome:       ds 1
wGuestN:        ds 1            ; home: how many critters are visiting (0-3),
wGuestOf:       ds 3            ; their biomes,
wGuestNext:     ds 1            ; who comes first this time
wGuestAfter:    ds 1            ; and the time after
wClockHi:       ds 1            ; frames of play, DAY_LEN x 256 to a day
wClockLo:       ds 1
wLight:         ds 1            ; 0 day, 1 dusk or dawn, 2 night
wShadeStep:     ds 1            ; BG palettes still to recolour in VBlank (6-1)
wGroundPals:    ds 72           ; each biome's ground colours in this light (for borders)
wGiant:         ds 1            ; a sleepy giant's room (one critter, 32x32)
wPeekHere:      ds 1            ; Cuddle: the last critter is hiding behind a bush
wSingPos:       ds 1            ; Cuddle: the next note of wMelody a flower sings
wSingSfx:       ds 6            ; that note as a sound effect
wPalBuf:        ds 32           ; BG palettes 1-4 as they should look now
wMapBiome:      ds 1
wMapMarkN:      ds 1            ; map: burrows whose treasure the album lacks,
wMapMarks:      ds 32           ; as sprite y, x (at most 16)
wStartHold:     ds 1            ; frames the map's way out has been held; Cuddle in play:
                                ; frames Select has ($FF: let go of it first)
wMapIdle:       ds 1            ; Cuddle: the map closes by itself (counts every 4 frames)
wTitleHold:     ds 1            ; title, a saved Cuddle world: frames a direction was held
wTitlePress:    ds 1            ; title: the direction that counts this frame

wFurDirty:      ds 1            ; recolour the bunny's fur in the next VBlank
wPointsShown:   ds 1            ; the points the HUD last showed (0 once cleared)
wTitleX:        ds 1            ; title: where the bunny stands
wTintDirty:     ds 1            ; title: retint the background in the next VBlank
wTreeRedraw:    ds 1            ; tree: redraw it all in the next VBlank
wTrail:         ds TRAIL_LEN * 2 ; where the bunny has been (x, y), for the friends' line
wTrailHead:     ds 1
wFollowers:     ds 1            ; friends in the line on this screen
wBurstX:        ds 1            ; the star burst when a critter calms down
wBurstY:        ds 1
wBurstT:        ds 1            ; frames left
; ---- Adventure: burrows and the rooms below them
wUnder:         ds 1            ; 1 while in the room under this screen
wBurrowHere:    ds 1            ; a burrow (or, below, the way up) to hop into
wBurrowX:       ds 1            ; its top-left, in pixels
wBurrowY:       ds 1
wUpX:           ds 1            ; below: where the burrow is up above (saved instead)
wUpY:           ds 1
wSides:         ds 1            ; Adventure: the screen's open sides (E 1, S 2, W 4, N 8)
wMazeKeys:      ds 4 * 5        ; four blocks' world mazes, one per block parity (x & 1,
                                ; y & 1), so any 2x2 blocks fit: valid, seed hi, lo, x, y
wMazes:         ds 4 * 64       ; per screen of a block: bit 0 open east, 1 open south,
                                ; (while making it) 2 seen, 4-5 the way back
wMazeBase:      ds 2            ; the block in use: its 64 bytes in wMazes
wMazeStart:     ds 1
wMazeCur:       ds 1
wMazeWays:      ds 4
wSideX:         ds 1            ; ScreenSides' screen, its place in the block, the answer
wSideY:         ds 1
wSideI:         ds 1
wSideOut:       ds 1
wMapX:          ds 1            ; the map: the screen of the square being drawn
wMapY:          ds 1

; ---- the current screen
wRngHi:         ds 1
wRngLo:         ds 1
wBiome:         ds 1
wCells:         ds 80           ; 10x8 blocks: 0 ground, 1 decoration, 2-3 obstacle
; ---- where the screen sits in the 32x32 map, and smooth scrolling
wOrgRow:        ds 1            ; tile row and column of the screen's top-left
wOrgCol:        ds 1
wSCX:           ds 1            ; written to rSCX/rSCY in VBlank
wSCY:           ds 1
wScrollDir:     ds 1            ; 0 or SCROLL_RIGHT/LEFT/DOWN/UP
wScrollS:       ds 1            ; pixels scrolled so far
wScrollTotal:   ds 1            ; 160 across, 128 up or down
wNewRow:        ds 1            ; where the next screen goes
wNewCol:        ds 1
wJobIdx:        ds 1            ; parts of the next screen drawn so far
wJobCount:      ds 1
wJobK:          ds 1
wJobH:          ds 1
wJobMin:        ds 1
wJobDl:         ds 1
wDrawCells:     ds 80           ; wCells as drawn: 4/5 = the next biome's ground at a border
wNeedA:         ds 1            ; biome + 1 beyond the left or right edge, if not this one
wSideA:         ds 1            ; 0 left, 1 right
wNeedB:         ds 1            ; biome + 1 beyond the top or bottom edge, if not this one
wSideB:         ds 1            ; 0 top, 1 bottom
wSlotA:         ds 1            ; biome + 1 whose ground is in FRINGE_TILES / BG palette 6
wSlotB:         ds 1            ; ... in FRINGE_TILES + 4 / BG palette 7
wLoadA:         ds 1            ; parts of slot A still to copy in VBlank (3, 2, 1)
wLoadB:         ds 1
wOldNeedA:      ds 1
wOldNeedB:      ds 1
wJobReady:      ds 1            ; the next part is worked out (below)
wJobD:          ds 1
wJobE:          ds 1
wJobB:          ds 1
wJobC:          ds 1
wJobLate:       ds 1            ; set if a part ever ran past VBlank (tests)
wRunDCell:      ds 1
wRunDR:         ds 1
wRunDC:         ds 1
wOldBiome:      ds 1
wMapRow:        ds 1            ; the map screen's drawing position
wMapCol:        ds 1
wCarrotCell:    ds 1
wCarrotHere:    ds 1
wCarrotX:       ds 1
wCarrotY:       ds 1

; ---- the bunny
wFacing:        ds 1            ; 0 right, 1 left
wAnim:          ds 1            ; walk animation counter
wMoving:        ds 1
wHop:           ds 1            ; frames left in a hop
wBlink:         ds 1            ; adventure: frames of blinking after a bump
wKnock:         ds 1            ; frames left of being knocked back
wKnockSX:       ds 1            ; knock-back step per frame (signed)
wKnockSY:       ds 1
wDropHere:      ds 1            ; adventure: a dropped carrot to pick up again
wDropX:         ds 1
wDropY:         ds 1

; ---- critters: MAX_CRITTERS records of CRIT_SIZE bytes (see critter.asm)
wCritCount:     ds 1
wCritCell:      ds 3            ; the blocks they started on (MAX_CRITTERS)
wCritters:      ds 30           ; MAX_CRITTERS x CRIT_SIZE
; the one being worked on is copied here and back
wCX:            ds 1            ; top-left, like the bunny
wCY:            ds 1
wCState:        ds 1
wCTimer:        ds 1
wCDir:          ds 1            ; wandering: 0 right, 1 left, 2 down, 3 up, 4 stay
wCSX:           ds 1            ; leaping: step per frame (signed)
wCSY:           ds 1
wCFace:         ds 1            ; 0 right, 1 left
wCHP:           ds 1            ; adventure: 0 = calm (a friend for the rest of the visit)
wCFlash:        ds 1            ; frames of flashing after a shot hits it
wCIdx:          ds 1

; ---- adventure: shots, the weapon balloon, skills
wAim:           ds 1            ; 0 right, then clockwise in eighths (2 down, 4 left, 6 up)
wFireCD:        ds 1            ; frames until the next shot
wShots:         ds 36           ; MAX_SHOTS x SHOT_SIZE: x, y (centre), vx, vy, life, flags
wTier:          ds 1            ; how tough this screen's critters are
wBubbles:       ds 1            ; hits the bubble can still take
wMendTimer:     ds 1            ; counts down in fours of frames to the next bubble
wHopSub:        ds 1
wLvlFlash:      ds 1            ; frames of the level-up star over the bunny
wBalState:      ds 1            ; BAL_NONE / FLY / POP / CAPSULE
wBalType:       ds 1            ; unused (the draw that picks it keeps the world the same)
wBalX:          ds 1
wBalY:          ds 1
wBalTimer:      ds 1
wTreeCur:       ds 1            ; the skill tree's cursor, 0-8
wTreeDirty:     ds 1            ; redraw the description in the next VBlank
wFriendDone:    ds 1            ; this screen is already in the friends list

; ---- sound
wMelody:        ds 32           ; semitone per step, or $FF for a rest
wMusBiome:      ds 1            ; the biome the melody belongs to ($FF = none)
wMusPos:        ds 1
wMusTimer:      ds 1
wSfxPtrLo:      ds 1
wSfxPtrHi:      ds 1            ; 0 = no sound effect playing
wSfxTimer:      ds 1

; ---- scratch
wWobble:        ds 1            ; FIZZ: which way the next shot turns
wTmp:           ds 6

SECTION "HRAM", HRAM[$FF8A]
hVBlank:        ds 1            ; set by the VBlank interrupt

DEF STATE_TITLE EQU 0
DEF STATE_PLAY  EQU 1
DEF STATE_MAP   EQU 2
DEF SAVE_SIZE   EQU wSaveEnd - wSaveStart
DEF OLD_SAVE_SIZE EQU wOldSaveEnd - wSaveStart
DEF FAM_SIZE    EQU wFamEnd - wFamStart
DEF SAVE6_SIZE  EQU wSave6End - wSaveStart
DEF SAVE5_SIZE  EQU wSave5End - wSaveStart
DEF STATE_TREE  EQU 3
DEF STATE_ALBUM EQU 4
DEF MODE_CUDDLE    EQU 0
DEF MODE_ADVENTURE EQU 1

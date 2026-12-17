; title.asm - the title screen.
;
; Left and Right pick the way to play: the heart is Cuddle mode (for a
; toddler: nothing can hurt the bunny), the star is Adventure mode (critters
; warn, then leap; A hops, B boops). Any of A, B or Start plays.
; A saved world carries on where it was left, in the mode it was played in.
; Holding Select for 2 seconds makes a new world (a new seed); a toddler
; mashing buttons won't do that by accident.

DEF NEW_WORLD_HOLD EQU 120

TitleEnter:
    call LcdOff
    xor a
    ld [wGameState], a
    ld [wSelectHold], a
    ld hl, MAP0
    ld bc, 32 * 18
    xor a
    call MemFill
    ld hl, MAP0 + 3 * 32 + 4
    ld de, TxtTitle
    call PrintText
    ld hl, MAP0 + 13 * 32 + 4
    ld de, TxtPressStart
    call PrintText
    ld hl, MAP0 + 15 * 32 + 6
    ld de, TxtSeed
    call PrintText
    ld hl, MAP0 + 16 * 32 + 6
    ld de, TxtBest
    call PrintText
    ld hl, MAP0 + 11 * 32 + 2
    ld de, TxtCuddle
    call PrintText
    ld hl, MAP0 + 11 * 32 + 10
    ld de, TxtAdventure
    call PrintText
    ld hl, MAP0 + 8 * 32 + 4    ; the two pictures
    ld a, BG_HEART
    call Put2x2
    ld hl, MAP0 + 8 * 32 + 14
    ld a, BG_STAR
    call Put2x2
    ld a, [wIsCGB]              ; their palettes, in VRAM bank 1 (colour only)
    cp $11
    jr nz, .grey
    ld a, 1
    ldh [rVBK], a
    ld hl, MAP0 + 8 * 32 + 4
    ld a, 6
    call Fill2x2
    ld hl, MAP0 + 8 * 32 + 14
    ld a, 7
    call Fill2x2
    xor a
    ldh [rVBK], a
.grey:
    call LoadGame               ; carry set if there is a saved world
    ld a, 0
    jr nc, .nosave
    inc a
.nosave:
    ld [wHasSave], a
    and a
    call z, NewWorld
    call DrawTitleSeed
    call DrawTitleBest
    call TitleMusic
    xor a
    ld [wHop], a
    call FaceMode
    call TitleBunny
    call TitleArrow
    ld a, LCDC_TITLE
    ldh [rLCDC], a
    ret

; The seed's four hex digits (LCD off, or in VBlank).
DrawTitleSeed:
    ld hl, MAP0 + 15 * 32 + 11
    ld a, [wSeedLo]
    ld b, a
    ld a, [wSeedHi]
    jp PrintHex4

; The best carrot count, 4 digits (LCD off, or in VBlank).
DrawTitleBest:
    ld hl, MAP0 + 16 * 32 + 11
    ld a, [wBestLo]
    ld b, a
    ld a, [wBestHi]
    jp PrintHex4

; Title music: the meadow tune of this seed.
TitleMusic:
    ld a, $FF
    ld [wMusBiome], a
    xor a
    jp StartMelody

; A fresh world: a new seed from the divider and frame counter, nothing collected.
NewWorld:
    ldh a, [rDIV]
    ld b, a
    ld a, [wFrame]
    xor b
    ld [wSeedHi], a
    ldh a, [rDIV]
    rlca
    ld b, a
    ld a, [wJoyHeld]
    add a, b
    ld b, a
    ld a, [wFrame]
    add a, b
    ld [wSeedLo], a
    xor a
    ld [wRegionX], a
    ld [wRegionY], a
    ld [wCarrotsHi], a
    ld [wCarrotsLo], a
    ld [wRingCount], a
    ld [wRingIdx], a
    ld [wFriendCount], a
    ld [wFriendIdx], a
    ld a, 72
    ld [wPlayerX], a
    ld a, 56
    ld [wPlayerY], a
    jp ResetGrowth

; Tiles A..A+3 as a 2x2 block at HL (top-left, top-right, bottom-left, bottom-right).
Put2x2:
    ld [hl+], a
    inc a
    ld [hl-], a
    inc a
    ld de, 32
    add hl, de
    ld [hl+], a
    inc a
    ld [hl], a
    ret

; A in a 2x2 block at HL.
Fill2x2:
    ld [hl+], a
    ld [hl-], a
    ld de, 32
    add hl, de
    ld [hl+], a
    ld [hl], a
    ret

; The bunny looks at the chosen picture.
FaceMode:
    ld a, [wMode]
    xor 1
    ld [wFacing], a
    ret

; Pick mode A, with a little sound if it changed.
SetMode:
    ld b, a
    ld a, [wMode]
    cp b
    ret z
    ld a, b
    ld [wMode], a
    call FaceMode
    ld hl, SfxPick
    jp SfxPlay

; A bouncing arrow over the chosen picture.
TitleArrow:
    ld hl, ShadowOAM + 56
    ld a, [wFrame]
    and 16
    rrca
    rrca
    rrca
    add a, 68
    ld [hl+], a
    ld a, [wMode]
    and a
    ld a, 44
    jr z, .x
    ld a, 124
.x:
    ld [hl+], a
    ld a, SPR_ARROW
    ld [hl+], a
    ld a, $13
    ld [hl], a
    ret

; The bunny in the middle of the screen, and no carrot.
TitleBunny:
    ld b, 72
    ld c, 64
    call DrawBunny
    jp HideCarrot

TitleUpdate:
    ; the bunny hops on the spot now and then
    ld a, [wFrame]
    and 63
    jr nz, .nohop
    ld a, HOP_LEN
    ld [wHop], a
.nohop:
    call HopTick
    call TitleBunny
    ; left and right pick the mode
    ld a, [wJoyPressed]
    and PAD_LEFT
    jr z, .noleft
    ld a, MODE_CUDDLE
    call SetMode
.noleft:
    ld a, [wJoyPressed]
    and PAD_RIGHT
    jr z, .noright
    ld a, MODE_ADVENTURE
    call SetMode
.noright:
    call TitleArrow
    ; hold Select for a new world
    ld a, [wJoyHeld]
    and PAD_SELECT
    jr z, .noselect
    ld a, [wSelectHold]
    inc a
    ld [wSelectHold], a
    cp NEW_WORLD_HOLD
    jr nz, .buttons
    call NewWorld
    xor a
    ld [wHasSave], a
    ld a, 1
    ld [wSeedDirty], a
    call TitleMusic
    jr .buttons
.noselect:
    xor a
    ld [wSelectHold], a
.buttons:
    ld a, [wJoyPressed]
    and PAD_A | PAD_B | PAD_START
    ret z
    jp PlayEnter

; title.asm - the title screen.
;
; Any of A, B or Start plays. A saved world carries on where it was left.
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
    call LoadGame               ; carry set if there is a saved world
    ld a, 0
    jr nc, .nosave
    inc a
.nosave:
    ld [wHasSave], a
    and a
    call z, NewWorld
    call DrawTitleSeed
    call TitleMusic
    xor a
    ld [wFacing], a
    ld [wHop], a
    call TitleBunny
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
    ld a, 72
    ld [wPlayerX], a
    ld a, 56
    ld [wPlayerY], a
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

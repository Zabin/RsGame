; title.asm - the title screen.
;
; Left and Right pick the way to play: the heart is Cuddle mode (for a
; toddler: nothing can hurt the bunny), the star is Adventure mode (critters
; warn, then leap; A hops, B boops). Any of A, B or Start plays.
; A saved world carries on where it was left, in the mode it was played in.
; Holding Select for 2 seconds makes a new world (a new seed); a toddler
; mashing buttons won't do that by accident.
; The bunny hops over to the chosen picture, the background takes the mode's
; tint, and the saved Adventure bunny's level and weapon show under the star.

DEF NEW_WORLD_HOLD EQU 120
DEF TITLE_X_CUDDLE EQU 52       ; where the bunny stands beside each picture
DEF TITLE_X_ADVENTURE EQU 92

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
    ld a, 1
    ld [wGoldDirty], a          ; the saved bunny may be golden
    call DrawTitleSeed
    call DrawTitleBest
    call DrawTitleLevel
    call TitleMusic
    xor a
    ld [wHop], a
    call FaceMode
    call TitleTarget
    ld [wTitleX], a
    call TitleTint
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

; The saved Adventure bunny under the star: "LV04 FIZZ" (LCD off, or in VBlank).
DrawTitleLevel:
    ld hl, MAP0 + 12 * 32 + 10
    ld a, LETTER_L
    ld [hl+], a
    ld a, LETTER_V
    ld [hl+], a
    ld a, [wLevel]              ; two decimal digits
    ld b, 0
.tens:
    cp 10
    jr c, .lv
    sub 10
    inc b
    jr .tens
.lv:
    swap b
    or b
    call PrintBCD
    inc hl
    xor a
    ld [hl+], a
    ld a, [wWeapon]             ; the weapon's name, 5 tiles
    ld b, a
    add a, a
    add a, a
    add a, b
    ld e, a
    ld d, 0
    push hl
    ld hl, WeaponNames
    add hl, de
    ld d, h
    ld e, l
    pop hl
    ld b, 5
    jp PrintFixed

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
    ld [wDugCount], a
    ld [wDugIdx], a
    ld [wDeepCount], a
    ld [wDeepIdx], a
    ld a, 72
    ld [wPlayerX], a
    ld a, 56
    ld [wPlayerY], a
    ld [wGoldDirty], a          ; (any non-zero) a new bunny is white again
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
    ld a, 1
    ld [wTintDirty], a
    ld hl, SfxPick
    jp SfxPlay

; A = where the bunny stands for the chosen mode.
TitleTarget:
    ld a, [wMode]
    and a
    ld a, TITLE_X_CUDDLE
    ret z
    ld a, TITLE_X_ADVENTURE
    ret

; The background colour of the text and both pictures takes the mode's tint
; (colour only; LCD off, or in VBlank).
TitleTint:
    ld a, [wIsCGB]
    cp $11
    ret nz
    ld a, [wMode]
    add a, a
    ld e, a
    ld d, 0
    ld hl, TitleTints
    add hl, de
    ld a, [hl+]
    ld d, [hl]
    ld e, a
    ld c, $80                   ; BG palettes 0, 6 and 7, colour 0
    call .one
    ld c, $80 | (6 * 8)
    call .one
    ld c, $80 | (7 * 8)
.one:
    ld a, c
    ldh [rBCPS], a
    ld a, e
    ldh [rBCPD], a
    ld a, d
    ldh [rBCPD], a
    ret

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

; The bunny beside the chosen picture, and no carrot.
TitleBunny:
    ld a, [wTitleX]
    ld b, a
    ld c, 64
    call DrawBunny
    jp HideCarrot

TitleUpdate:
    ; the bunny hops over to the chosen picture, then on the spot now and then
    call TitleTarget
    ld hl, wTitleX
    cp [hl]
    jr z, .still
    jr c, .left
    inc [hl]
    jr .moving
.left:
    dec [hl]
.moving:
    ld a, [wHop]
    and a
    jr nz, .nohop
    jr .hop
.still:
    ld a, [wFrame]
    and 63
    jr nz, .nohop
.hop:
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

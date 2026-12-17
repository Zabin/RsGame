; play.asm - walking about: the bunny, hopping, screens and carrots.

DEF HOP_LEN    EQU 16
DEF EDGE_RIGHT EQU 144          ; furthest the bunny's left edge goes (160 - 16)
DEF EDGE_DOWN  EQU 112          ; (128 - 16)

PlayEnter:
    ld a, STATE_PLAY
    ld [wGameState], a
    ; fall through

; Build, draw and save the screen at wRegionX/Y. Music changes with the biome.
EnterRegion:
    call GenRegion
    ld a, [wBiome]
    ld b, a
    ld a, [wMusBiome]
    cp b
    ld a, b
    call nz, StartMelody
    call LcdOff
    call LoadBiomePalettes
    call DrawRegion
    call DrawHud
    call UpdateSprites
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    jp SaveGame

PlayUpdate:
    ; A or B: hop!
    ld a, [wJoyPressed]
    and PAD_A | PAD_B
    jr z, .nohop
    ld a, [wHop]
    and a
    jr nz, .nohop
    ld a, HOP_LEN
    ld [wHop], a
    ld hl, SfxHop
    call SfxPlay
.nohop:
    call HopTick
    xor a
    ld [wMoving], a
    call MoveX
    ret c                       ; went to another screen
    call MoveY
    ret c
    ld a, [wMoving]
    and a
    jr z, .still
    ld hl, wAnim
    inc [hl]
.still:
    call CheckCarrot
    jp UpdateSprites

HopTick:
    ld a, [wHop]
    and a
    ret z
    dec a
    ld [wHop], a
    ret

; Left/right. Carry set if the bunny walked off the screen.
MoveX:
    ld a, [wJoyHeld]
    bit 4, a                    ; right
    jr nz, .right
    bit 5, a                    ; left
    jr nz, .left
    and a
    ret
.right:
    xor a
    ld [wFacing], a
    ld a, [wPlayerX]
    cp EDGE_RIGHT
    jr nc, .exitright
    inc a
    jr .try
.left:
    ld a, 1
    ld [wFacing], a
    ld a, [wPlayerX]
    and a
    jr z, .exitleft
    dec a
.try:
    ld b, a
    ld a, [wPlayerY]
    ld c, a
    call Blocked
    ccf
    ret nc                      ; blocked: stay put (carry clear)
    ld a, b
    ld [wPlayerX], a
    ld a, 1
    ld [wMoving], a
    and a
    ret
.exitright:
    ld hl, wRegionX
    inc [hl]
    xor a
    ld [wPlayerX], a
    jr NewScreen
.exitleft:
    ld hl, wRegionX
    dec [hl]
    ld a, EDGE_RIGHT
    ld [wPlayerX], a
    jr NewScreen

; Up/down. Carry set if the bunny walked off the screen.
MoveY:
    ld a, [wJoyHeld]
    bit 7, a                    ; down
    jr nz, .down
    bit 6, a                    ; up
    jr nz, .up
    and a
    ret
.down:
    ld a, [wPlayerY]
    cp EDGE_DOWN
    jr nc, .exitdown
    inc a
    jr .try
.up:
    ld a, [wPlayerY]
    and a
    jr z, .exitup
    dec a
.try:
    ld c, a
    ld a, [wPlayerX]
    ld b, a
    call Blocked
    ccf
    ret nc
    ld a, c
    ld [wPlayerY], a
    ld a, 1
    ld [wMoving], a
    and a
    ret
.exitdown:
    ld hl, wRegionY
    inc [hl]
    xor a
    ld [wPlayerY], a
    jr NewScreen
.exitup:
    ld hl, wRegionY
    dec [hl]
    ld a, EDGE_DOWN
    ld [wPlayerY], a
    ; fall through

NewScreen:
    call EnterRegion
    scf
    ret

; Pick up the carrot if the bunny is on it.
CheckCarrot:
    ld a, [wCarrotHere]
    and a
    ret z
    ld a, [wCarrotX]
    ld b, a
    ld a, [wPlayerX]
    call Near
    ret nc
    ld a, [wCarrotY]
    ld b, a
    ld a, [wPlayerY]
    call Near
    ret nc
    xor a
    ld [wCarrotHere], a
    ld a, [wCarrotsLo]
    add a, 1
    daa
    ld [wCarrotsLo], a
    ld a, [wCarrotsHi]
    adc a, 0
    daa
    ld [wCarrotsHi], a
    ld a, 1
    ld [wHudDirty], a
    call AddToRing
    ld hl, SfxCarrot
    call SfxPlay
    jp SaveGame

; Carry set if A and B are less than 10 pixels apart.
Near:
    sub b
    jr nc, .pos
    cpl
    inc a
.pos:
    cp 10
    ret

; Sprites for the bunny (at wPlayerX/Y) and the carrot.
UpdateSprites:
    ld a, [wPlayerX]
    ld b, a
    ld a, [wPlayerY]
    ld c, a
    call DrawBunny
    ld a, [wCarrotHere]
    and a
    jr z, HideCarrot
    ld hl, ShadowOAM + 8
    ld a, [wFrame]              ; the carrot bobs gently
    and 32
    rrca
    rrca
    rrca
    rrca
    rrca
    ld b, a
    ld a, [wCarrotY]
    add a, 16
    sub b
    ld c, a
    ld a, [wCarrotX]
    add a, 8
    ld b, a
    ld d, SPR_CARROT
    ld e, $11                   ; palette 1 (colour) / OBP1 (grey)
    call TwoObjects
    ret

HideCarrot:
    xor a
    ld [ShadowOAM + 8], a
    ld [ShadowOAM + 12], a
    ret

; The bunny with its top-left at pixel (B, C), lifted by the hop.
DrawBunny:
    ld a, [wHop]
    ld e, a
    ld d, 0
    ld hl, HopHeight
    add hl, de
    ld a, c
    add a, 16
    sub [hl]
    ld c, a
    ld a, b
    add a, 8
    ld b, a
    ld d, SPR_BUNNY_A
    ld a, [wHop]
    and a
    jr nz, .hopframe
    ld a, [wAnim]
    and 8
    jr z, .frame
.hopframe:
    ld d, SPR_BUNNY_B
.frame:
    ld hl, ShadowOAM
    ld e, 0
    ld a, [wFacing]
    and a
    jr z, TwoObjects
    ld e, $20                   ; mirrored
    ; fall through

; Two 8x16 objects at HL: screen (B, C) in OAM units, tiles D..D+3, flags E.
; With the mirror flag the halves swap sides.
TwoObjects:
    ld a, c
    ld [hl+], a
    ld a, b
    ld [hl+], a
    ld a, e
    and $20
    ld a, d
    jr z, .left
    add a, 2
.left:
    ld [hl+], a
    ld a, e
    ld [hl+], a
    ld a, c
    ld [hl+], a
    ld a, b
    add a, 8
    ld [hl+], a
    ld a, e
    and $20
    ld a, d
    jr nz, .right
    add a, 2
.right:
    ld [hl+], a
    ld a, e
    ld [hl+], a
    ret

; How high the bunny is, by frames left in the hop (index 0 = on the ground).
HopHeight:
    db 0, 2, 4, 6, 7, 8, 9, 9, 10, 9, 9, 8, 7, 6, 4, 2, 0

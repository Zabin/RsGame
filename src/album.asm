; album.asm - Adventure's treasure album: Select on the map turns to it. One
; place for each biome's treasure (the prize of the rooms below burrows), a
; "?" until it is found. Any button goes back to the screen. Finding all nine
; turns the bunny golden. The album is saved, and a new world empties it.

AlbumEnter:
    call LcdOff                 ; the map already set the scroll and origin to 0
    ld a, STATE_ALBUM
    ld [wGameState], a
    ld hl, ShadowOAM            ; no sprites
    ld b, 40
    xor a
.hide:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .hide
    ld hl, MAP0                 ; clear the 16 rows above the HUD
    ld bc, 16 * 32
    call MemFill
    ld a, [wIsCGB]
    cp $11
    jr nz, .grey
    ld a, 1
    ldh [rVBK], a
    ld hl, MAP0
    ld bc, 16 * 32
    xor a
    call MemFill
    xor a
    ldh [rVBK], a
    ld hl, AlbumPals
    ld a, $80 | 8               ; BG palettes 1-4
    ldh [rBCPS], a
    ld b, 32
    call .pal
    ld a, $80 | (6 * 8)         ; and 6-7
    ldh [rBCPS], a
    ld b, 16
    call .pal
.grey:
    ; the heading: "TREASURES 3 OF 9"
    call AlbumCount
    cp NUM_BIOMES
    jr nz, .some
    ld hl, MAP0 + 32 + 1
    ld de, TxtAllNine
    call PrintText
    jr .places
.some:
    push af
    ld hl, MAP0 + 32 + 2
    ld de, TxtTreasures
    call PrintText
    pop af
    inc hl
    inc a                       ; digit tiles start at 1
    ld [hl+], a
    inc hl
    ld de, TxtOfNine
    call PrintText
.places:
    ld c, 0                     ; C = biome
.place:
    ld b, 0
    ld hl, AlbumSpots           ; DE = where its picture goes
    add hl, bc
    add hl, bc
    ld a, [hl+]
    ld e, a
    ld d, [hl]
    push de
    ld hl, wTreasures
    add hl, bc
    ld a, [hl]
    and a
    ld h, d
    ld l, e
    ld a, ALBUM_TILES + NUM_BIOMES * 4
    jr z, .unfound              ; the "?", in the text's colours
    ld a, [wIsCGB]
    cp $11
    jr nz, .tiles
    ld a, 1
    ldh [rVBK], a
    push hl
    ld hl, AlbumPalOf
    add hl, bc
    ld a, [hl]
    pop hl
    push hl
    call Fill2x2
    pop hl
    xor a
    ldh [rVBK], a
.tiles:
    ld a, c
    add a, a
    add a, a
    add a, ALBUM_TILES
.unfound:
    call Put2x2
    ; its name under the picture, two tiles further left
    ld a, c
    add a, a
    add a, c
    add a, a                    ; x6 letters
    ld e, a
    ld d, 0
    ld hl, AlbumNames
    add hl, de
    ld d, h
    ld e, l
    pop hl
    push bc
    ld bc, 2 * 32 - 2
    add hl, bc
    ld b, 6
    call PrintFixed
    pop bc
    call Ribbon
    inc c
    ld a, c
    cp NUM_BIOMES
    jr nz, .place
    call RibbonCount            ; under them, once there is one: "RIBBONS 3 OF 9"
    and a
    jr z, .shown
    cp NUM_BIOMES
    jr nz, .few
    ld hl, MAP0 + 15 * 32 + 2
    ld de, TxtAllRibbons
    call PrintText
    jr .shown
.few:
    push af
    ld hl, MAP0 + 15 * 32 + 3
    ld de, TxtRibbons
    call PrintText
    pop af
    inc hl
    inc a
    ld [hl+], a
    inc hl
    ld de, TxtOfNine
    call PrintText
.shown:
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    ret
.pal:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .pal
    ret

; A ribbon beside picture C if its biome's giant was calmed. Keeps C.
Ribbon:
    ld b, 0
    ld hl, wRibbons
    add hl, bc
    ld a, [hl]
    and a
    ret z
    ld hl, AlbumSpots
    add hl, bc
    add hl, bc
    ld a, [hl+]
    ld h, [hl]
    add a, 2
    ld l, a
    ld [hl], RIBBON_TILE
    ld a, [wIsCGB]
    cp $11
    ret nz
    ld a, 1
    ldh [rVBK], a
    ld [hl], 5                  ; the carrot's orange
    xor a
    ldh [rVBK], a
    ret

AlbumUpdate:
    ld a, [wJoyPressed]
    and PAD_A | PAD_B | PAD_SELECT | PAD_START
    ret z
    jp BackToScreen

; A = how many of the nine treasures are found. Uses HL, B, C.
AlbumCount:
    ld hl, wTreasures
    jr CountNine
; A = how many ribbons the album has.
RibbonCount:
    ld hl, wRibbons
CountNine:
    ld b, NUM_BIOMES
    ld c, 0
.one:
    ld a, [hl+]
    and a
    jr z, .no
    inc c
.no:
    dec b
    jr nz, .one
    ld a, c
    ret

; The bunny's fur and ears, plain and in a bubble (sprite palettes 0 and 5,
; colours 1 and 2): golden fur with a full album, else as it always was; the
; ears are the player's own colour. In VBlank.
BunnyFur:
    xor a
    ld [wFurDirty], a
    ld a, [wPlayer]
    add a, a
    ld e, a
    ld d, 0
    ld hl, EarPals
    add hl, de
    ld a, [hl+]
    ld d, [hl]
    ld e, a                     ; DE = the ears
    call AlbumCount
    cp NUM_BIOMES
    ld hl, GoldFur
    ld a, $80 | 2
    jr z, .golden
    ld hl, PalSprites + 2
    call .set
    ld hl, PalSprites + 5 * 8 + 2
    ld a, $80 | (5 * 8 + 2)
    jr .set
.golden:
    call .set
    ld hl, GoldFur
    ld a, $80 | (5 * 8 + 2)
.set:                           ; A = where, HL = the fur colour, DE = the ears
    ldh [rOCPS], a
    ld a, [hl+]
    ldh [rOCPD], a
    ld a, [hl]
    ldh [rOCPD], a
    ld a, e
    ldh [rOCPD], a
    ld a, d
    ldh [rOCPD], a
    ret

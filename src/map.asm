; map.asm - Select shows a map of the 9x7 screens around the bunny, each
; coloured by its biome, with the bunny blinking in the middle and the best
; carrot count under it. Any button goes back, but in Adventure Select turns
; the page to the treasure album (album.asm), and holding Start for 2 seconds
; passes the game on: it saves and goes back to the title.

DEF MAP_COLS EQU 9
DEF MAP_ROWS EQU 7
DEF PASS_HOLD EQU 120

MapEnter:
    call LcdOff
    ld a, STATE_MAP
    ld [wGameState], a
    xor a
    ld [wHop], a
    ld [wStartHold], a
    ld [wSCX], a
    ld [wSCY], a
    ldh [rSCX], a
    ldh [rSCY], a
    ld [wOrgRow], a             ; the screen comes back at the map's top-left
    ld [wOrgCol], a
    ld hl, MAP0                 ; clear the 16 rows above the HUD
    ld bc, 16 * 32
    xor a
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
    ld a, $80 | 8               ; BG palettes 1-3: three biome colours each
    ldh [rBCPS], a
    ld hl, MapPals
    ld b, 24
.pal:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .pal
.grey:
    ; the screens, row by row
    xor a
    ld [wMapRow], a
.row:
    xor a
    ld [wMapCol], a
.cell:
    ld a, [wMapCol]
    sub MAP_COLS / 2
    ld b, a
    ld a, [wRegionX]
    add a, b
    ld b, a
    ld a, [wMapRow]
    sub MAP_ROWS / 2
    ld c, a
    ld a, [wRegionY]
    add a, c
    ld c, a
    call BiomeAt
    ld c, 0                     ; C = biome / 3, A = biome mod 3
.div3:
    cp 3
    jr c, .divided
    sub 3
    inc c
    jr .div3
.divided:
    add a, a
    add a, a
    add a, MAP_TILES
    ld b, a
    push bc
    call MapCellAddr
    ld a, b
    call Put2x2
    pop bc
    ld a, [wIsCGB]
    cp $11
    jr nz, .next
    ld a, 1
    ldh [rVBK], a
    call MapCellAddr
    ld a, c
    inc a                       ; palette 1 + biome / 3
    call Fill2x2
    xor a
    ldh [rVBK], a
.next:
    ld hl, wMapCol
    inc [hl]
    ld a, [hl]
    cp MAP_COLS
    jr nz, .cell
    ld hl, wMapRow
    inc [hl]
    ld a, [hl]
    cp MAP_ROWS
    jr nz, .row
    ld hl, MAP0 + 1
    ld de, TxtPass
    call PrintText
    ; the best count under the map
    ld hl, MAP0 + 15 * 32 + 6
    ld de, TxtBest
    call PrintText
    ld hl, MAP0 + 15 * 32 + 11
    ld a, [wBestLo]
    ld b, a
    ld a, [wBestHi]
    call PrintHex4
    call MapSprites
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    ret

; HL = the map tile of cell (wMapCol, wMapRow): row 1 + 2r, column 1 + 2c.
MapCellAddr:
    ld a, [wMapRow]
    add a, a
    inc a
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl                  ; row * 32
    ld a, [wMapCol]
    add a, a
    inc a
    add a, l
    ld l, a
    ld a, h
    adc a, HIGH(MAP0)
    ld h, a
    ret

; The bunny on the middle screen, blinking; nothing else.
MapSprites:
    ld hl, ShadowOAM + 8
    ld b, 33
    xor a
.hide:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .hide
    call HideCombat
    ld b, 8 + (MAP_COLS / 2) * 16   ; the middle cell's pixel position
    ld c, 8 + (MAP_ROWS / 2) * 16
    call DrawBunny
    ld a, [wFrame]
    and 16
    ret z
    xor a
    ld [ShadowOAM], a
    ld [ShadowOAM + 4], a
    ret

MapUpdate:
    ld a, [wJoyHeld]
    and PAD_START
    ld hl, wStartHold
    jr nz, .start
    ld [hl], a
    jr .buttons
.start:
    inc [hl]
    ld a, [hl]
    cp PASS_HOLD
    jr z, PassGame
.buttons:
    ld a, [wJoyPressed]
    and PAD_A | PAD_B | PAD_SELECT
    jp z, MapSprites
    and PAD_SELECT
    jr z, BackToScreen
    ld a, [wMode]
    and a
    jp nz, AlbumEnter
    jr BackToScreen

; Save and start over from the title, just as if the game was switched on.
PassGame:
    call SaveGame
    ld a, [wIsCGB]
    jp Start

; From the map or the album back to the screen.
BackToScreen:
    call LcdOff
    ld a, STATE_PLAY
    ld [wGameState], a
    call LoadBiomePalettes
    call LoadFringes            ; the album borrows BG palettes 6 and 7
    call DrawRegion
    call UpdateSprites
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    ret

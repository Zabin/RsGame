; map.asm - Select shows a map of the 9x7 screens around the bunny, each
; coloured by its biome, with the bunny blinking in the middle and the best
; carrot count under it. Any button goes back, but in Adventure Select turns
; the page to the treasure album (album.asm); there the map also shows the open
; burrows, with a star blinking on those whose treasure the album lacks. Also holding Start for 2 seconds
; passes the game on: it saves and goes back to the title.
; In Cuddle, so that a small child stays in the game: Select has to be held for
; 1.5 seconds to open the map (PlayUpdate), any button but Start and Select goes
; back, the map closes by itself after 10 seconds, and the way out is Start and
; Select, only those two, held together for 2 seconds.

DEF MAP_COLS EQU 9
DEF MAP_ROWS EQU 7
DEF PASS_HOLD EQU 120
DEF MAP_HOLD EQU 90
DEF MAP_IDLE EQU 150            ; times 4 frames

MapEnter:
    call LcdOff
    ld hl, $8000 + MAP_WALLS * 16   ; the walls borrow the garden's tiles
    ld de, MapWallTiles
    ld bc, 15 * 16
    call MemCopy
    ld a, STATE_MAP
    ld [wGameState], a
    xor a
    ld [wHop], a
    ld [wStartHold], a
    ld [wMapIdle], a
    ld [wMapMarkN], a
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
    ld a, b
    ld [wMapX], a
    ld a, c
    ld [wMapY], a
    call BiomeAt
    ld [wMapBiome], a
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
    jr nz, .burrow
    ld a, 1
    ldh [rVBK], a
    call MapCellAddr
    ld a, c
    inc a                       ; palette 1 + biome / 3
    call Fill2x2
    xor a
    ldh [rVBK], a
.burrow:
    call MapWalls
    call MapBurrow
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
    ld a, [wMode]
    and a
    jr nz, .way
    ld de, TxtPassCuddle
.way:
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

; Adventure: if the screen of cell (wMapCol, wMapRow) has an open burrow, show
; it, and note it for a star if the album lacks its treasure.
MapBurrow:
    ld a, [wMode]
    and a
    ret z
    ld a, [wRegionX]
    push af
    ld b, a
    ld a, [wMapCol]
    sub MAP_COLS / 2
    add a, b
    ld [wRegionX], a
    ld a, [wRegionY]
    push af
    ld b, a
    ld a, [wMapRow]
    sub MAP_ROWS / 2
    add a, b
    ld [wRegionY], a
    call BurrowOpen
    pop bc
    ld a, b
    ld [wRegionY], a
    pop bc
    ld a, b
    ld [wRegionX], a
    ret nc
    ld a, [wMapBiome]
    ld e, a
    ld c, a                     ; its colour on the map: biome mod 3
.mod3:
    ld a, c
    cp 3
    jr c, .colour
    sub 3
    ld c, a
    jr .mod3
.colour:
    push de
    call MapCellAddr
    pop de
    ld a, c
    add a, MAP_BURROW
    ld [hl], a
    ld d, 0
    ld hl, wTreasures
    add hl, de
    ld a, [hl]
    and a
    ret nz
    ld hl, wMapMarkN
    ld a, [hl]
    cp 16
    ret nc
    inc [hl]
    add a, a
    ld e, a
    ld hl, wMapMarks
    add hl, de
    ld a, [wMapRow]
    swap a
    add a, 16 + 8 + 4
    ld [hl+], a
    ld a, [wMapCol]
    swap a
    add a, 8 + 8 + 7
    ld [hl], a
    ret

; Carry set if screen (wRegionX, wRegionY) has a burrow that is still open:
; a dead end of the world maze, not home, its treasure not taken.
BurrowOpen:
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    or b
    ret z                       ; home has none (carry clear)
    call ScreenSides
    call OneWay
    ret nz                      ; (carry clear)
    ld hl, wDugCount
    call FindPair
    ccf
    ret

; Adventure: the world maze's walls on the east and south sides of the square
; for screen (wMapX, wMapY): thick lines in the square's own tiles.
MapWalls:
    ld a, [wMode]
    and a
    ret z
    ld a, [wMapX]
    ld b, a
    ld a, [wMapY]
    ld c, a
    call ScreenSides
    cpl
    and 3                       ; bit 0: closed east, bit 1: closed south
    ret z
    ld d, a
    ld a, [wMapBiome]
.mod3:
    cp 3
    jr c, .colour
    sub 3
    jr .mod3
.colour:
    ld e, a
    add a, a
    add a, a
    add a, e
    add a, MAP_WALLS
    ld e, a                     ; this colour's five wall tiles
    push de
    call MapCellAddr
    pop de
    bit 0, d
    jr z, .below
    inc hl
    ld [hl], e                  ; top-right, walled on the right
    dec hl
.below:
    ld bc, 32
    add hl, bc
    bit 1, d
    jr z, .corner
    ld a, e
    inc a
    ld [hl], a                  ; bottom-left, walled below
.corner:
    inc hl
    ld a, d                     ; bottom-right: right, below or both
    add a, e
    inc a
    ld [hl], a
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

; The bunny on the middle screen, blinking, and stars on burrows worth a visit
; (they blink the other way round).
MapSprites:
    ld hl, ShadowOAM + 8
    ld b, 36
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
    jr z, .stars
    xor a
    ld [ShadowOAM], a
    ld [ShadowOAM + 4], a
    ret
.stars:
    ld a, [wMapMarkN]
    and a
    ret z
    ld b, a
    ld de, wMapMarks
    ld hl, ShadowOAM + 16
.star:
    ld a, l
    cp CROWN_OAM                ; that one is the crown's
    jr nz, .free
    add a, 4
    ld l, a
.free:
    ld a, [de]
    ld [hl+], a
    inc de
    ld a, [de]
    ld [hl+], a
    inc de
    ld a, SPR_STAR
    ld [hl+], a
    ld a, $13
    ld [hl+], a
    dec b
    jr nz, .star
    ret

MapUpdate:
    ld a, [wMode]
    and a
    jr nz, .quick
    ld hl, wStartHold
    ld a, [wJoyHeld]
    cp PAD_START | PAD_SELECT
    jr nz, .notout
    inc [hl]                    ; a grown-up on the way out: it stays open
    ld a, [hl]
    cp PASS_HOLD
    jr z, PassGame
    jp MapSprites
.notout:
    ld [hl], 0
    ld a, [wJoyPressed]
    and $FF ^ (PAD_START | PAD_SELECT)
    jr nz, BackToScreen
    ld a, [wFrame]
    and 3
    jp nz, MapSprites
    ld hl, wMapIdle
    inc [hl]
    ld a, [hl]
    cp MAP_IDLE
    jr z, BackToScreen
    jp MapSprites
.quick:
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
    ld a, $FF                   ; Select has to be let go first (Cuddle)
    ld [wStartHold], a
    call LoadBiomePalettes
    call LoadBiomeTiles         ; the map borrows the garden's tiles for walls
    call LoadFringes            ; the album borrows BG palettes 6 and 7
    call DrawRegion
    call UpdateSprites
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    ret

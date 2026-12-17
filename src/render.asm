; render.asm - LCD on/off, palettes, drawing a screen, the HUD and text.

; Switch the LCD off (waits for VBlank). Safe to call when it is already off.
LcdOff:
    ldh a, [rLCDC]
    bit 7, a
    ret z
.wait:
    ldh a, [rLY]
    cp 144
    jr c, .wait
    ldh a, [rLCDC]
    res 7, a
    ldh [rLCDC], a
    ret

; Colour palettes that never change, and the grey ones for an original Game Boy.
InitPalettes:
    ld a, $E4
    ldh [rBGP], a
    ld a, $D0                   ; bunny: white, pink -> light grey, outline black
    ldh [rOBP0], a
    ld a, $E4
    ldh [rOBP1], a
    ld a, $80                   ; BG palette 0, auto-increment
    ldh [rBCPS], a
    ld hl, PalText
    ld b, 8
    call .copybg
    ld a, $80 | (5 * 8)         ; BG palette 5: the HUD carrot
    ldh [rBCPS], a
    ld hl, PalHudCarrot
    ld b, 8
    call .copybg
    ld a, $80 | (6 * 8)         ; BG palettes 6 and 7: the title's mode pictures
    ldh [rBCPS], a
    ld hl, PalTitle
    ld b, 16
    call .copybg
    ld a, $80                   ; sprite palettes 0-4: bunny, carrot, critter,
    ldh [rOCPS], a              ; icons, boop puff
    ld hl, PalSprites
    ld b, 40
.obj:
    ld a, [hl+]
    ldh [rOCPD], a
    dec b
    jr nz, .obj
    ret
.copybg:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .copybg
    ret

; BG palettes 1-4 and the critter's sprite palette for the current biome
; (LCD must be off).
LoadBiomePalettes:
    ld a, [wBiome]
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl                  ; x32 bytes per biome
    ld de, BiomePals
    add hl, de
    ld a, $80 | 8               ; palette 1, colour 0
    ldh [rBCPS], a
    ld b, 32
.loop:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .loop
    ld a, [wBiome]
    add a, a
    add a, a
    add a, a
    ld e, a
    ld d, 0
    ld hl, CritterPals
    add hl, de
    ld a, $80 | (2 * 8)         ; sprite palette 2
    ldh [rOCPS], a
    ld b, 8
.crit:
    ld a, [hl+]
    ldh [rOCPD], a
    dec b
    jr nz, .crit
    ret

; Copy the current biome's block and critter tiles into their VRAM slots
; (LCD off). Only one biome is in VRAM at a time, so all biomes fit.
LoadBiomeTiles:
    ld a, [wBiome]
    ld d, a
    ld e, 0                     ; x256 bytes per biome
    ld hl, BiomeTiles
    add hl, de
    ld d, h
    ld e, l
    ld hl, $8000 + BLOCK_TILES * 16
    ld bc, 256
    call MemCopy
    ld a, [wBiome]
    ld l, 0
    srl a
    rr l                        ; x128 bytes per biome
    ld h, a
    ld de, CritterTiles
    add hl, de
    ld d, h
    ld e, l
    ld hl, $8000 + SPR_CRITTER * 16
    ld bc, 128
    jp MemCopy

; Draw the 10x8 blocks of wCells to the top 20x16 tiles of MAP0 (LCD off).
DrawRegion:
    ld a, BLOCK_TILES           ; first tile of the loaded biome's blocks
    ld [wTmp], a
    ld de, wCells
    ld hl, MAP0
    ld c, 8                     ; rows
.row:
    ld b, 10                    ; blocks per row
.block:
    ld a, [de]
    inc de
    push de
    ld e, a                     ; block kind 0-3
    add a, a
    add a, a
    ld d, a
    ld a, [wTmp]
    add a, d                    ; first of its four tiles
    ld [hl+], a                 ; top-left
    inc a
    ld [hl-], a                 ; top-right
    push hl
    push af
    ld a, l
    add a, 32
    ld l, a
    ld a, h
    adc a, 0
    ld h, a
    pop af
    inc a
    ld [hl+], a                 ; bottom-left
    inc a
    ld [hl], a                  ; bottom-right
    ; attributes: palette = kind + 1, in VRAM bank 1 (Game Boy Color only:
    ; on the original there is no bank 1 and they would land on the tiles)
    ld a, [wIsCGB]
    cp $11
    jr nz, .noattr
    ld a, 1
    ldh [rVBK], a
    ld a, e
    inc a
    ld [hl-], a
    ld [hl], a
    pop hl
    ld [hl+], a
    ld [hl-], a
    xor a
    ldh [rVBK], a
    jr .attrdone
.noattr:
    pop hl
.attrdone:
    inc hl
    inc hl
    pop de
    dec b
    jr nz, .block
    ld a, l                     ; next block row: skip to 2 tile rows down
    add a, 64 - 20
    ld l, a
    ld a, h
    adc a, 0
    ld h, a
    dec c
    jr nz, .row
    ret

; The HUD lives in the window: a carrot and the count (LCD off).
DrawHud:
    ld hl, MAP1
    ld bc, 64
    xor a
    call MemFill
    ld a, 1
    ldh [rVBK], a
    ld hl, MAP1
    ld bc, 64
    xor a
    call MemFill
    ld a, 5                     ; the carrot icon uses palette 5
    ld [MAP1 + 1], a
    ld [MAP1 + 33], a
    xor a
    ldh [rVBK], a
    ld a, 38
    ld [MAP1 + 1], a
    ld a, 39
    ld [MAP1 + 33], a
    ; fall through

; Four digits of the carrot count (safe in VBlank).
DrawHudDigits:
    ld hl, MAP1 + 3
    ld a, [wCarrotsHi]
    call .two
    ld a, [wCarrotsLo]
.two:
    ld b, a
    swap a
    and $0F
    inc a                       ; digit tiles start at 1
    ld [hl+], a
    ld a, b
    and $0F
    inc a
    ld [hl+], a
    ret

; Print tiles from DE (ending in $FF) at HL.
PrintText:
    ld a, [de]
    cp $FF
    ret z
    ld [hl+], a
    inc de
    jr PrintText

; Four hex digits of A (high) and B (low) at HL.
PrintHex4:
    call .byte
    ld a, b
.byte:
    ld c, a
    swap a
    and $0F
    inc a
    ld [hl+], a
    ld a, c
    and $0F
    inc a
    ld [hl+], a
    ret

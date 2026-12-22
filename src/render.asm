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
    ld a, $80                   ; sprite palettes 0-7: bunny, carrot, critter, icons,
    ldh [rOCPS], a              ; puff and shots, bunny in a bubble, treasure, burrow
    ld hl, PalSprites
    ld b, 64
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
    ld hl, PalText              ; undo the title's tint: BG palettes 0, 6, 7
    ld a, $80
    call .colour0
    ld hl, PalTitle
    ld a, $80 | (6 * 8)
    call .colour0
    ld hl, PalTitle + 8
    ld a, $80 | (7 * 8)
    call .colour0
    call BuildPals
    ld a, $80 | 8               ; palette 1, colour 0
    ldh [rBCPS], a
    ld hl, wPalBuf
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
    ld a, [wBiome]              ; sprite palette 6: the treasure of its rooms below
    add a, a
    add a, a
    add a, a
    ld e, a
    ld d, 0
    ld hl, TreasurePals
    add hl, de
    ld a, $80 | (6 * 8)
    ldh [rOCPS], a
    ld b, 8
.treasure:
    ld a, [hl+]
    ldh [rOCPD], a
    dec b
    jr nz, .treasure
    ld hl, PalSprites + 7 * 8   ; sprite palette 7: the burrow (a visitor at home)
    ld b, 8
.burrow:
    ld a, [hl+]
    ldh [rOCPD], a
    dec b
    jr nz, .burrow
    ld a, [wIsHome]
    and a
    jp nz, GuestPalettes
    ret

.colour0:
    ldh [rBCPS], a
    ld a, [hl+]
    ldh [rBCPD], a
    ld a, [hl]
    ldh [rBCPD], a
    ret

; wPalBuf = BG palettes 1-4 as they should look: the biome's, at home with the
; garden's flowers in place of the decorations, in the light of the hour, or
; dimmer in a room below.
BuildPals:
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
    ld d, h
    ld e, l
    ld hl, wPalBuf
    ld bc, 32
    call MemCopy
    ld a, [wIsHome]
    and a
    jr z, .nogarden
    ld hl, wPalBuf + 8 + 2      ; palette 2, colours 1-3
    ld de, PalGarden
    ld bc, 6
    call MemCopy
.nogarden:
    ld a, [wUnder]
    and a
    jr nz, .shaded
    ld a, [wLight]
    and a
    ret z
.shaded:
    ld hl, wPalBuf
    ld b, 16
.dim:
    ld e, [hl]
    inc hl
    ld d, [hl]
    ld a, [wUnder]
    and a
    push af
    call nz, Dim
    pop af
    call z, Shade
    ld a, d
    ld [hl-], a
    ld a, e
    ld [hl+], a
    inc hl
    dec b
    jr nz, .dim
    ret

; Colour DE (BGR 5-5-5) at three quarters of its brightness: (c >> 1) + (c >> 2),
; each part masked to its own channel so nothing spills into the next.
Dim:
    push hl
    ld h, d
    ld l, e
    srl h
    rr l
    ld a, l
    and $EF
    ld l, a
    ld a, h
    and $3D
    ld h, a
    srl d
    rr e
    srl d
    rr e
    ld a, e
    and $E7
    ld e, a
    ld a, d
    and $1C
    ld d, a
    add hl, de
    ld d, h
    ld e, l
    pop hl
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
    ld h, a
    ld l, 0                     ; x256 bytes per biome
    ld de, CritterTiles
    add hl, de
    ld d, h
    ld e, l
    ld hl, $8000 + SPR_CRITTER * 16
    ld bc, 256
    call MemCopy
    ld a, [wGiant]
    and a
    jp nz, GiantArt
    ld a, [wIsHome]
    and a
    ret z
    ld de, TileData + GARDEN_TILES * 16     ; (a giant may have used their place)
    ld hl, $8000 + GARDEN_TILES * 16
    ld bc, 28 * 16
    call MemCopy
    jp GuestTiles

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
    ld a, [wMode]
    and a
    jr z, DrawHudDigits
    ld a, [wIsCGB]              ; Adventure: the level star, in the carrot's colours
    cp $11
    jr nz, .grey
    ld a, 1
    ldh [rVBK], a
    ld a, 5
    ld [MAP1 + 8], a
    ld [MAP1 + 40], a
    ld [MAP1 + 18], a           ; "+N" points waiting, in the star's colours
    ld [MAP1 + 19], a
    xor a
    ldh [rVBK], a
.grey:
    ld a, HUD_STAR
    ld [MAP1 + 8], a
    inc a
    ld [MAP1 + 40], a
    ; fall through

; The carrot count, and in Adventure the level, the weapon and its level, and
; the bubbles (safe in VBlank).
DrawHudDigits:
    ld hl, MAP1 + 3
    ld a, [wCarrotsHi]
    call .two
    ld a, [wCarrotsLo]
    call .two
    ld a, [wMode]
    and a
    ret z
    ld a, [wLevel]              ; two decimal digits (at most 20)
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
    ld hl, MAP1 + 9
    call .two
    ld a, [wWeapon]             ; the weapon's letter and level
    ld e, a
    ld d, 0
    ld hl, WeaponTiles
    add hl, de
    ld a, [hl]
    ld [MAP1 + 12], a
    ld hl, wRanks - 1           ; its rank in the tree (the wand has none)
    add hl, de
    ld a, e
    and a
    jr z, .wand
    ld a, [hl]
    inc a
.wand:
    ld [MAP1 + 13], a
    ld hl, MAP1 + 15            ; one bubble each
    ld a, [wBubbles]
    ld b, a
    ld c, 3
.bubble:
    xor a
    dec b
    bit 7, b
    jr nz, .empty
    ld a, HUD_BUBBLE
.empty:
    ld [hl+], a
    dec c
    jr nz, .bubble
    ; points waiting: "+N" at the right, blinking (on half of each 64 frames)
    xor a
    ld [MAP1 + 18], a
    ld [MAP1 + 19], a
    ld a, [wPoints]
    ld [wPointsShown], a
    and a
    ret z
    ld b, a
    ld a, [wFrame]
    and 32
    ret nz
    ld a, PLUS_TILE
    ld [MAP1 + 18], a
    ld a, b
    cp 10
    jr c, .onedigit
    ld a, 9                     ; 9 or more shows as 9
.onedigit:
    inc a                       ; digit tiles start at 1
    ld [MAP1 + 19], a
    ret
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

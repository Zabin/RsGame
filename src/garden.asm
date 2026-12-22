; garden.asm - the family garden, on the home screen of every world. Each player
; has 8 spots and their own flower; every 10 carrots they ever picked is a step:
; sprout, flower, bloom, then the next spot. Only the drawing changes: flowers
; stand on ground that is open in every world and the bunny walks over them.
; Mirrors worldref.garden().

; Put the garden into wDrawCells, in place of the biome's own decorations
; (their palette is the garden's here, see BuildPals).
DrawGarden:
    ld hl, wDrawCells
    ld b, 80
.clear:
    ld a, [hl]
    dec a
    jr nz, .keep
    ld [hl], a
.keep:
    inc hl
    dec b
    jr nz, .clear
    ld hl, GardenSpots
    ld c, 0                     ; C = player
.player:
    push hl
    ld b, 0
    ld hl, wPickedAll
    add hl, bc
    add hl, bc
    ld a, [hl+]                 ; tens of carrots, at most 24
    cp 3
    jr nc, .full
    ld b, a                     ; hundreds x 10
    add a, a
    add a, a
    add a, b
    add a, a
    ld b, a
    ld a, [hl]
    swap a
    and $0F
    add a, b
    cp 24
    jr c, .steps
.full:
    ld a, 24
.steps:
    ld b, a                     ; B = steps left to give out
    pop hl
    ld e, 8
.spot:
    ld a, b
    and a
    jr z, .bare
    cp 3
    jr c, .stage
    ld a, 3
.stage:                         ; A = this spot's stage, 1-3
    ld d, a
    ld a, b
    sub d
    ld b, a
    ld a, d
    dec a
    jr z, .kind                 ; a sprout looks the same for everyone
    add a, c
    add a, c
.kind:
    add a, GARDEN_SPROUT
    ld d, a
    push hl
    push de
    ld e, [hl]
    ld d, 0
    ld hl, wDrawCells
    add hl, de
    pop de
    ld [hl], d
    pop hl
.bare:
    inc hl
    dec e
    jr nz, .spot
    inc c
    ld a, c
    cp 3
    jr nz, .player
    ret

; ---------------------------------------------------------------- visitors
; Calming every critter in a biome's room sends one of them to the family garden
; (wGuests). At home up to three at a time take the place of the screen's own
; critters, starting with whoever is next in turn.

; wGuestN and wGuestOf for this visit.
PickGuests:
    xor a
    ld [wGuestN], a
    ld a, [wIsHome]
    and a
    ret z
    ld b, NUM_BIOMES
    ld a, [wGuestNext]
    ld c, a                     ; C = biome
.look:
    push bc
    ld b, 0
    ld hl, wGuests
    add hl, bc
    pop bc
    ld a, [hl]
    and 1
    jr z, .next
    ld hl, wGuestN
    ld a, [hl]
    cp 3
    ret nc
    inc [hl]
    ld e, a
    ld d, 0
    ld hl, wGuestOf
    add hl, de
    ld [hl], c
.next:
    inc c
    ld a, c
    cp NUM_BIOMES
    jr c, .in
    ld c, 0
.in:
    ld a, c
    ld [wGuestAfter], a
    dec b
    jr nz, .look
    ret

; Their two walking frames into VRAM (LCD off).
GuestTiles:
    ld c, 0
.guest:
    ld a, [wGuestN]
    cp c
    ret z
    push bc
    call GuestBiome
    add a, HIGH(CritterTiles)   ; x256 bytes per biome
    ld d, a
    ld e, LOW(CritterTiles)
    ld a, c                     ; 128 bytes each
    rrca
    and $80
    ld l, a
    ld a, c
    srl a
    ld h, a
    ld bc, $8000 + GUEST_TILES * 16
    add hl, bc
    ld bc, 128
    call MemCopy
    pop bc
    inc c
    jr .guest

; Their colours into sprite palettes 2, 6 and 7 (LCD off).
GuestPalettes:
    ld c, 0
.guest:
    ld a, [wGuestN]
    cp c
    ret z
    ld b, 0
    ld hl, GuestAttrs
    add hl, bc
    ld a, [hl]
    and 7
    add a, a
    add a, a
    add a, a
    or $80
    ldh [rOCPS], a
    call GuestBiome
    add a, a
    add a, a
    add a, a
    ld e, a
    ld d, 0
    ld hl, CritterPals
    add hl, de
    ld b, 8
.byte:
    ld a, [hl+]
    ldh [rOCPD], a
    dec b
    jr nz, .byte
    inc c
    jr .guest

; A = the biome of visitor C.
GuestBiome:
    ld b, 0
    ld hl, wGuestOf
    add hl, bc
    ld a, [hl]
    ret

GuestAttrs:
    db $12, $16, $17

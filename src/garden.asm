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

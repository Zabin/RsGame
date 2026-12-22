; light.asm - day and night. While the bunny plays, wClock counts frames; a day
; is about 4 minutes of daylight, a dusk, 2 of night and a dawn. Only the
; background colours change (worldref.shade), so the bunny and the critters stay
; easy to see. Rooms below burrows have their own dim. In Cuddle critters doze
; at night; in Adventure they notice the bunny from less far away.

; Every frame of play: count, and when the light changes start recolouring.
ClockTick:
    ld hl, wClockLo
    inc [hl]
    ret nz
    ld hl, wClockHi
    inc [hl]
    ld a, [hl]
    cp DAY_LEN
    jr c, .inday
    xor a
    ld [hl], a
.inday:
    call LightAt
    ld hl, wLight
    cp [hl]
    ret z
    ld [hl], a
    call BuildGrounds
    call BuildPals
    ld a, 6                     ; one palette a VBlank
    ld [wShadeStep], a
    ret

; A = the light at time A (wClockHi).
LightAt:
    ld b, 0
    cp DUSK_AT
    jr c, .is
    inc b
    cp NIGHT_AT
    jr c, .is
    cp DAWN_AT
    jr nc, .is
    inc b
.is:
    ld a, b
    ret

; In VBlank: BG palette 1-4 (the biome's), 6 or 7 (the ground across a border).
ShadeStep:
    ld a, [wGameState]
    cp STATE_PLAY
    ret nz                      ; (coming back from the map loads them all anyway)
    ld hl, wShadeStep
    ld a, [hl]
    dec [hl]
    cp 5
    jr nc, .border
    ld b, a                     ; palettes 4 to 1
    dec a
    add a, a
    add a, a
    add a, a
    ld e, a
    ld d, 0
    ld hl, wPalBuf
    add hl, de
    ld a, b
    jr .write
.border:
    ld hl, wSlotA
    ld b, 6
    jr nz, .slot
    ld hl, wSlotB
    inc b
.slot:
    ld a, [hl]
    and a
    ret z
    dec a
    push bc
    call GroundPal
    pop bc
    ld a, b
.write:                         ; 8 bytes from HL into BG palette A
    add a, a
    add a, a
    add a, a
    or $80
    ldh [rBCPS], a
    ld b, 8
.byte:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .byte
    ldh a, [rLY]                ; for the tests: did it finish inside VBlank?
    cp 144
    ret nc
    ld a, 1
    ld [wJobLate], a
    ret

; HL = biome A's ground colours in this light.
GroundPal:
    add a, a
    add a, a
    add a, a
    ld e, a
    ld d, 0
    ld hl, wGroundPals
    add hl, de
    ret

; wGroundPals: the first palette of each biome in this light.
BuildGrounds:
    ld de, BiomePals
    ld hl, wGroundPals
    ld c, NUM_BIOMES
.biome:
    ld b, 4
    push bc
.colour:
    ld a, [de]
    ld c, a
    inc de
    ld a, [de]
    inc de
    push de
    ld d, a
    ld e, c
    call Shade
    ld a, e
    ld [hl+], a
    ld a, d
    ld [hl+], a
    pop de
    dec b
    jr nz, .colour
    ld a, e                     ; on to the next biome's 32 bytes
    add a, 24
    ld e, a
    jr nc, .same
    inc d
.same:
    pop bc
    dec c
    jr nz, .biome
    ret

; Colour DE in this light: at dusk all but red at three quarters, at night blue
; at three quarters and the rest at half. Keeps BC, HL.
Shade:
    ld a, [wLight]
    and a
    ret z
    push bc
    ld b, d
    ld c, e                     ; BC = the colour as it was
    push af
    call Dim
    pop af
    dec a
    jr nz, .night
    ld a, e
    and $E0
    ld e, a
    ld a, c
    and $1F
    or e
    ld e, a
    pop bc
    ret
.night:
    srl b
    rr c
    ld a, c
    and $EF
    ld e, a
    ld a, d
    and $7C
    ld d, a
    ld a, b
    and $01
    or d
    ld d, a
    pop bc
    ret

; Carry set if the critter in wCX... is dozing: Cuddle, at night, left alone.
; Keeps BC, DE, HL.
Dozing:
    ld a, [wParty]              ; nobody sleeps through a party
    and a
    ret nz
    ld a, [wMode]
    and a
    ret nz
    ld a, [wLight]
    cp 2
    jr nz, .awake
    ld a, [wCState]
    cp CR_WANDER
    jr nz, .awake
    scf
    ret
.awake:
    and a
    ret

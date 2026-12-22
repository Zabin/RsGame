; party.asm - a party on the home screen: a fanfare and bursts of stars. There is
; one when a spot of this player's garden has come into full bloom since the last
; visit (30 carrots each), and on every visit once all 8 have, or once the album
; has all nine ribbons. Only a look: nothing to win, in either mode.

DEF PARTY_LEN EQU 240           ; x2 frames: 8 seconds
DEF GARDEN_SPOTS_EACH EQU 8

; On entering a screen, after its critters are placed.
PartyCheck:
    xor a
    ld [wParty], a
    ld a, [wIsHome]
    and a
    ret z
    call FullBlooms             ; B = this player's
    ld hl, wPartied
    ld a, [hl]
    ld [hl], b
    cp b
    jr c, .party                ; more than last time
    ld a, b
    cp GARDEN_SPOTS_EACH
    jr z, .party
    call RibbonCount
    cp NUM_BIOMES
    ret nz
.party:
    ld a, PARTY_LEN
    ld [wParty], a
    ld hl, SfxAllNine
    jp SfxPlay

; B = how many of this player's garden spots are in full bloom, 0-8.
FullBlooms:
    ld b, GARDEN_SPOTS_EACH
    ld a, [wPickedHi]
    cp 3
    ret nc
    ld c, a                     ; tens of carrots: hundreds x 10 + tens
    add a, a
    add a, a
    add a, c
    add a, a
    ld c, a
    ld a, [wPickedLo]
    swap a
    and $0F
    add a, c
    cp 3 * GARDEN_SPOTS_EACH
    ret nc
    ld b, 0
.three:
    sub 3
    ret c
    inc b
    jr .three

; Every frame of play: a burst of stars somewhere, twice a second.
PartyTick:
    ld a, [wParty]
    and a
    ret z
    ld b, a
    ld a, [wFrame]
    and 1
    ret nz
    ld a, b
    dec a
    ld [wParty], a
    and 15
    ret nz
    call Rand
    and 127
    add a, 24
    ld [wBurstX], a
    call Rand
    and 63
    add a, 36
    ld [wBurstY], a
    ld a, BURST_LEN
    ld [wBurstT], a
    ret

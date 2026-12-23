; party.asm - a party on the home screen: a fanfare and bursts of stars. There is
; one when a spot of this player's garden has come into full bloom since the last
; visit (30 carrots each), and on every visit once all 8 have, or once the album
; has all nine treasures or all nine ribbons. The critters hop along
; (DrawCritter). Coming home with all three, or in Cuddle with the 8 blooms, gives
; the bunny a crown for good.
; Only a look: nothing to win, in either mode.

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
    ld c, a
    and $80                     ; the crown stays
    or b
    ld [hl], a
    push bc
    call Coronation
    pop bc
    ld a, c
    and $7F
    cp b
    jr nc, .same
    call SendGifts              ; more than last time
    jr .party
.same:
    ld a, b
    cp GARDEN_SPOTS_EACH
    jr z, .party
    call RibbonCount
    cp NUM_BIOMES
    jr z, .party
    call AlbumCount
    cp NUM_BIOMES
    ret nz
.party:
    ld a, PARTY_LEN
    ld [wParty], a
    ld hl, SfxAllNine
    jp SfxPlay

; The crown, if B (full blooms), the ribbons and the treasures are all there. In
; Cuddle, which has no treasures or ribbons, the blooms are enough.
Coronation:
    ld a, b
    cp GARDEN_SPOTS_EACH
    ret nz
    ld a, [wMode]
    and a
    jr z, .crown
    call RibbonCount
    cp NUM_BIOMES
    ret nz
    call AlbumCount
    cp NUM_BIOMES
    ret nz
.crown:
    ld hl, wPartied
    set 7, [hl]
    ret

; Early in the table: a line shows only its first 10 objects, and a party has more.
DEF CROWN_OAM EQU 60

; At the end of every frame, on every screen: the crown on the tips of the
; bunny's ears, wherever its two objects were just put (hidden when they are).
DrawCrown:
    ld hl, ShadowOAM + CROWN_OAM
    ld a, [wPartied]
    rlca
    jr nc, .none
    ld a, [ShadowOAM]
    and a
    jr z, .none
    sub 3
    ld [hl+], a
    ld a, [ShadowOAM + 3]       ; facing left: the halves are swapped
    bit 5, a
    ld a, [ShadowOAM + 2]       ; mid hop the ears are a pixel further on
    jr nz, .left
    and 4
    rrca
    rrca
    add a, 4
    jr .x
.left:
    and 4
    rrca
    rrca
    cpl
    add a, 6                    ; 5, or 4 mid hop
.x:
    ld b, a
    ld a, [ShadowOAM + 1]
    add a, b
    ld [hl+], a
    ld a, SPR_CROWN
    ld [hl+], a
    ld [hl], $13                ; the stars' yellow
    ret
.none:
    ld [hl], 0
    ret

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

; ---------------------------------------------------------------- gifts
; A treasure taken, or a new full bloom, puts a gift box in the garden for each
; of the other two players: GIFT_CARROTS carrots a gift, up to 7 waiting. Kept
; in bits 1-3 of wGuests + player.

DEF GIFT_CARROTS EQU 3
DEF GIFT_X EQU 76               ; on the top row, between columns 4 and 5: always
DEF GIFT_Y EQU 0                ; open, and no garden spot
DEF GIFT_OAM EQU 148

SendGifts:
    ld hl, wGuests
    ld b, 0
.player:
    ld a, [wPlayer]
    cp b
    jr z, .next
    ld a, [hl]
    and $0E
    cp $0E
    jr z, .next                 ; no room for more
    inc [hl]
    inc [hl]
.next:
    inc hl
    inc b
    ld a, b
    cp 3
    jr nz, .player
    ret

; HL = this player's byte, A = its gifts x 2 (Z if none, or if not at home).
Gifts:
    ld a, [wPlayer]
    ld e, a
    ld d, 0
    ld hl, wGuests
    add hl, de
    ld a, [wIsHome]
    and a
    ret z
    ld a, [hl]
    and $0E
    ret

; Every frame of play: walk onto the box and it opens.
GiftTick:
    call Gifts
    ret z
    ld c, a
    ld a, [wPlayerX]
    add a, 4
    ld b, GIFT_X
    call Near
    ret nc
    ld a, [wPlayerY]
    ld b, GIFT_Y
    call Near
    ret nc
    ld a, [hl]
    and 1
    ld [hl], a
    srl c
    ld a, c
    add a, a
    add a, c                    ; x GIFT_CARROTS
    ld c, a
.carrot:
    push bc
    call PickCarrot
    pop bc
    dec c
    jr nz, .carrot
    ld a, PARTY_LEN / 2
    ld [wParty], a
    ld hl, SfxTreasure
    call SfxPlay
    jp SaveGame

DrawGift:
    call Gifts
    ld hl, ShadowOAM + GIFT_OAM
    jr nz, .show
    ld [hl], 0
    ret
.show:
    ld a, [wFrame]              ; it wobbles
    and 16
    swap a
    add a, GIFT_Y + 16
    ld [hl+], a
    ld a, GIFT_X + 8
    ld [hl+], a
    ld a, SPR_CAPSULE
    ld [hl+], a
    ld [hl], $13                ; the gift's palette
    ret

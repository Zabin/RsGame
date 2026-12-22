; save.asm - battery save: three players, each with a world of their own, and
; a family block they share. A world comes back from its seed, so a player is
; only the save block in ram.asm (SAVE_SIZE bytes).
;
; Save RAM: a page (256 bytes) each for players 0-2 and the family (page 3),
; then a second copy of all four, 4 pages on. A page is "BQ7!", the data and a
; checksum. The second copy is written first, so switching off half way
; through a save always leaves one good copy: the old one or the new one.
; Saves from before there were players ("BQ4!" to "BQ6!") sit where player 0
; goes, and are replaced only once the second copy is safe.

DEF SRAM_START EQU $A000
DEF SRAM_COPY EQU $A400
DEF FAMILY_PAGE EQU 3
DEF NUM_PLAYERS EQU 3

; Below a burrow the save puts the bunny back on the burrow up above (where
; the room is isn't saved: a loaded game starts above ground).
SaveGame:
    ld a, [wUnder]
    and a
    jr z, .save
    ld a, [wPlayerX]
    push af
    ld a, [wPlayerY]
    push af
    ld a, [wUpX]
    ld [wPlayerX], a
    ld a, [wUpY]
    ld [wPlayerY], a
    call .save
    pop af
    ld [wPlayerY], a
    pop af
    ld [wPlayerX], a
    ret
.save:
    ld a, [wPlayer]
    ld de, wSaveStart
    ld c, SAVE_SIZE
    call WriteBlock
    call StorePicked
    ; fall through

SaveFamily:
    ld a, FAMILY_PAGE
    ld de, wFamStart
    ld c, FAM_SIZE
    ; fall through

; C bytes from DE into both copies of page A.
WriteBlock:
    ld b, a
    push de
    push bc
    call BlockSum
    ld a, l
    ld [wSum], a
    ld a, h
    ld [wSum + 1], a
    pop bc
    pop de
    ld a, $0A
    ld [SRAM_ENABLE], a
    ld a, b
    add a, HIGH(SRAM_COPY)
    call .copy
    ld a, b
    add a, HIGH(SRAM_START)
    call .copy
    xor a
    ld [SRAM_ENABLE], a
    ret
.copy:
    ld h, a
    ld l, 0
    push bc
    push de
    ld de, SaveMagic
    ld b, 4
.magic:
    ld a, [de]
    ld [hl+], a
    inc de
    dec b
    jr nz, .magic
    pop de
    push de
.byte:
    ld a, [de]
    ld [hl+], a
    inc de
    dec c
    jr nz, .byte
    ld a, [wSum]
    ld [hl+], a
    ld a, [wSum + 1]
    ld [hl], a
    pop de
    pop bc
    ret

; This player's carrots ever picked, where the garden looks for them.
StorePicked:
    ld a, [wPlayer]
    add a, a
    ld e, a
    ld d, 0
    ld hl, wPickedAll
    add hl, de
    ld a, [wPickedHi]
    ld [hl+], a
    ld a, [wPickedLo]
    ld [hl], a
    ret

; HL = the checksum of the C bytes at DE (L their sum, H the sum of the sums,
; so swapped bytes show too). Leaves DE after them.
BlockSum:
    ld hl, 0
.byte:
    ld a, [de]
    inc de
    add a, l
    ld l, a
    add a, h
    ld h, a
    dec c
    jr nz, .byte
    ret

; C bytes of page A into DE: carry set if there was a good copy, else DE's
; bytes are left alone.
ReadBlock:
    ld b, a
    push de
    ld a, $0A
    ld [SRAM_ENABLE], a
    ld a, b
    add a, HIGH(SRAM_START)
    ld h, a
    call .valid
    jr z, .copy
    ld a, b
    add a, HIGH(SRAM_COPY)
    ld h, a
    call .valid
    jr z, .copy
    pop de
    xor a
    ld [SRAM_ENABLE], a
    ret                         ; carry clear after "xor a"
.copy:
    pop de
    ld l, 4
    call CopyOut
    scf
    ret
.valid:                         ; Z set if page H is whole. Keeps B, C, H.
    push bc
    push hl
    ld de, SaveMagic
    call IsMagic
    jr nz, .done
    ld d, h
    ld e, l
    call BlockSum
    ld a, [de]
    cp l
    jr nz, .done
    inc de
    ld a, [de]
    cp h
.done:
    pop hl
    pop bc
    ret

; C bytes from HL in save RAM to DE, then save RAM off.
CopyOut:
    ld a, [hl+]
    ld [de], a
    inc de
    dec c
    jr nz, CopyOut
    xor a
    ld [SRAM_ENABLE], a
    ret

; Z set if page H starts with the 4 bytes at DE; then HL is just after them.
IsMagic:
    ld l, 0
    ld b, 4
.byte:
    ld a, [de]
    cp [hl]
    ret nz
    inc de
    inc hl
    dec b
    jr nz, .byte
    ret                         ; Z from "dec b"

; Who played last (player 0 on a new cartridge).
LoadFamily:
    ld a, FAMILY_PAGE
    ld de, wFamStart
    ld c, FAM_SIZE
    call ReadBlock
    ld a, [wPlayer]
    cp NUM_PLAYERS
    ret c
    xor a
    ld [wPlayer], a
    ret

; Player wPlayer's save block: carry set if they have a saved world, else the
; block is all 0 (NewWorld fills in the rest).
LoadGame:
    ld hl, wSaveStart
    ld bc, SAVE_SIZE
    xor a
    call MemFill
    ld a, [wPlayer]
    ld de, wSaveStart
    ld c, SAVE_SIZE
    call ReadBlock
    jr c, .fill
    ld a, [wPlayer]             ; an older save becomes player 0; whatever it
    and a                       ; doesn't have stays 0
    ret nz                      ; carry clear after "and a"
    ld a, $0A
    ld [SRAM_ENABLE], a
    ld h, HIGH(SRAM_START)
    ld de, Save6Magic
    call IsMagic
    ld c, SAVE6_SIZE
    jr z, .older
    ld de, Save5Magic
    call IsMagic
    ld c, SAVE5_SIZE
    jr z, .older
    ld de, OldMagic
    call IsMagic
    ld c, OLD_SAVE_SIZE
    jr z, .older
    xor a
    ld [SRAM_ENABLE], a
    ret                         ; carry clear after "xor a"
.older:
    ld de, wSaveStart
    call CopyOut
    ld a, [wBestHi]             ; at least this many carrots were picked
    ld [wPickedHi], a
    ld a, [wBestLo]
    ld [wPickedLo], a
.fill:
    ld a, [wLevel]              ; never level 0
    and a
    jr nz, .level
    inc a
    ld [wLevel], a
.level:
    ld a, [wWeapon]             ; a weapon that isn't learnt is the wand
    and a
    jr z, .weapon
    cp 4
    jr nc, .wand
    ld e, a
    ld d, 0
    ld hl, wRanks - 1
    add hl, de
    ld a, [hl]
    and a
    jr nz, .weapon
.wand:
    xor a
    ld [wWeapon], a
.weapon:
    ld a, [wRanks + SK_BUBBLE]  ; the bubbles start full
    ld [wBubbles], a
    scf
    ret

SaveMagic:
    db "BQ7!"
Save6Magic:
    db "BQ6!"
Save5Magic:
    db "BQ5!"
OldMagic:
    db "BQ4!"

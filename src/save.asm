; save.asm - battery save. The whole world comes back from the seed, so only
; the seed, where the bunny is, the carrot count and the recent pickups are kept.

DEF SRAM_START EQU $A000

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
    ld a, $0A
    ld [SRAM_ENABLE], a
    ld hl, SRAM_START
    ld de, SaveMagic
    ld bc, 4
    call MemCopy
    ld de, wSaveStart
    ld bc, SAVE_SIZE
    call MemCopy
    xor a
    ld [SRAM_ENABLE], a
    ret

; Carry set (and the save block filled) if there is a saved world. A save
; from before the treasure album ("BQ5!") starts with an empty album; one from
; before the skill tree ("BQ4!") keeps its world and starts at level 1.
LoadGame:
    ld a, $0A
    ld [SRAM_ENABLE], a
    ld de, SaveMagic
    call .magic
    ld b, SAVE_SIZE
    jr z, .copy
    ld de, Save5Magic
    call .magic
    ld c, SAVE5_SIZE
    jr z, .older
    ld de, OldMagic
    call .magic
    jr nz, .none
    ld c, OLD_SAVE_SIZE
.older:
    push bc
    call ResetGrowth            ; whatever the old save doesn't have starts at 0
    pop bc
    ld b, c
.copy:
    ld hl, SRAM_START + 4
    ld de, wSaveStart
.byte:
    ld a, [hl+]
    ld [de], a
    inc de
    dec b
    jr nz, .byte
    xor a
    ld [SRAM_ENABLE], a
    ld a, [wLevel]              ; never level 0
    and a
    jr nz, .fill
    inc a
    ld [wLevel], a
.fill:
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
.none:
    xor a
    ld [SRAM_ENABLE], a
    ret                         ; carry clear after "xor a"
.magic:                         ; Z set if the 4 bytes at DE are at the start of save RAM
    ld hl, SRAM_START
    ld b, 4
.m:
    ld a, [de]
    cp [hl]
    ret nz
    inc de
    inc hl
    dec b
    jr nz, .m
    ret

SaveMagic:
    db "BQ6!"
Save5Magic:
    db "BQ5!"
OldMagic:
    db "BQ4!"

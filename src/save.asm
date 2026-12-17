; save.asm - battery save. The whole world comes back from the seed, so only
; the seed, where the bunny is, the carrot count and the recent pickups are kept.

DEF SRAM_START EQU $A000

SaveGame:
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

; Carry set (and the save block filled) if there is a saved world.
LoadGame:
    ld a, $0A
    ld [SRAM_ENABLE], a
    ld hl, SRAM_START
    ld de, SaveMagic
    ld b, 4
.magic:
    ld a, [de]
    cp [hl]
    jr nz, .none
    inc de
    inc hl
    dec b
    jr nz, .magic
    ld de, wSaveStart
    ld b, SAVE_SIZE
.copy:
    ld a, [hl+]
    ld [de], a
    inc de
    dec b
    jr nz, .copy
    xor a
    ld [SRAM_ENABLE], a
    scf
    ret
.none:
    xor a
    ld [SRAM_ENABLE], a
    ret                         ; carry clear after "xor a"

SaveMagic:
    db "BQ3!"

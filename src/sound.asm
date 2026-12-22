; sound.asm - seeded music and the sound effects.
;
; Channel 2 plays a 32-step melody made from the seed and the biome
; (pentatonic, so it never hits a wrong note). Channel 3 (wave) plays a
; soft bass every 4 steps. Channel 1 is for sound effects.

SoundInit:
    ld a, $80
    ldh [rNR52], a              ; sound on
    ld a, $77
    ldh [rNR50], a              ; full volume both sides
    ld a, $FF
    ldh [rNR51], a              ; every channel to both sides
    ld a, $80
    ldh [rNR21], a              ; melody: 50% duty
    xor a
    ldh [rNR30], a              ; wave off while its RAM is written
    ld hl, WAVE_RAM
    ld de, WaveShape
    ld b, 16
.wave:
    ld a, [de]
    ld [hl+], a
    inc de
    dec b
    jr nz, .wave
    ld a, $80
    ldh [rNR30], a
    ld a, $40
    ldh [rNR32], a              ; wave at half volume
    xor a
    ld [wSfxPtrHi], a
    ret

; Make the melody for biome A (from the seed) and start it.
StartMelody:
    ld [wMusBiome], a
    ld b, a
    ld c, 0
    ld d, SALT_MUSIC
    call RngFor
    ; HL = this biome's ten notes
    ld a, [wMusBiome]
    ld e, a
    add a, a
    add a, a
    add a, e
    add a, a                    ; x10
    ld e, a
    ld d, 0
    ld hl, MelodyNotes
    add hl, de
    ld de, wMelody
    ld b, 0                     ; step number
    ld c, 5                     ; scale degree
.step:
    call Rand
    ld [wTmp], a
    ld a, b
    and 3
    jr z, .note                 ; never a rest on the beat
    ld a, [wTmp]
    and 7
    jr nz, .note
    ld a, $FF
    jr .store
.note:
    ld a, [wTmp]
    rrca
    rrca
    rrca
    and 3                       ; 0-3 -> -2, -1, +1, +2
    cp 2
    jr nc, .up
    sub 2
    jr .move
.up:
    dec a
.move:
    add a, c
    bit 7, a
    jr z, .notneg
    cpl                         ; bounce off the bottom: -x
    inc a
    jr .degok
.notneg:
    cp 10
    jr c, .degok
    ld c, a                     ; bounce off the top: 18 - x
    ld a, 18
    sub c
.degok:
    ld c, a
    ld a, b
    cp 31
    jr nz, .last
    ld c, 5                     ; end on the root, ready to loop
.last:
    push hl
    ld a, l
    add a, c
    ld l, a
    ld a, h
    adc a, 0
    ld h, a
    ld a, [hl]
    pop hl
.store:
    ld [de], a
    inc de
    inc b
    ld a, b
    cp 32
    jr nz, .step
    xor a
    ld [wMusPos], a
    ld a, 1
    ld [wMusTimer], a
    ret

; Carry set when the tune is a lullaby, the same notes slower and softer: at
; night above ground, and beside a giant that fell asleep. Keeps A, BC, DE, HL.
Lullaby:
    push af
    ld a, [wUnder]
    and a
    jr nz, .below
    ld a, [wLight]
    cp 2
    jr z, .yes
.no:
    pop af
    and a
    ret
.below:
    ld a, [wGiant]
    and a
    jr z, .no
    ld a, [wCritters + 2]
    cp CR_SLEEP
    jr nz, .no
.yes:
    pop af
    scf
    ret

MusicTick:
    ld a, [wMusBiome]
    cp $FF
    jr nz, .on
    xor a                       ; the title plays the meadow tune
.on:
    ld [wTmp + 2], a
    ld hl, wMusTimer
    dec [hl]
    ret nz
    ld e, a
    ld d, 0
    ld hl, MusicTempo
    add hl, de
    ld a, [hl]
    call Lullaby
    jr nc, .tempo
    ld b, a                     ; half as slow again
    srl a
    add a, b
.tempo:
    ld [wMusTimer], a
    ; melody
    ld a, [wMusPos]
    ld e, a
    ld hl, wMelody
    add hl, de
    ld a, [hl]
    cp $FF
    jr z, .bass
    call NoteRegs
    call Lullaby
    ld a, $A3                   ; volume 10, fading
    jr nc, .loud
    ld a, $65                   ; softer, and ringing longer
.loud:
    ldh [rNR22], a
    ld a, e
    ldh [rNR23], a
    ld a, d
    or $80
    ldh [rNR24], a
.bass:
    call Lullaby
    ld b, 3
    jr nc, .every
    ld b, 15                    ; the bass only now and then
.every:
    ld a, [wMusPos]
    and b
    jr nz, .next
    ld a, [wTmp + 2]
    ld e, a
    ld d, 0
    ld hl, BassRoot
    add hl, de
    ld a, [wMusPos]
    and 16
    ld a, [hl]
    jr z, .root
    add a, 7                    ; the fifth
.root:
    call NoteRegs
    ld a, 200
    ldh [rNR31], a              ; short note
    ld a, $80
    ldh [rNR30], a
    ld a, e
    ldh [rNR33], a
    ld a, d
    or $C0                      ; trigger, stop after its length
    ldh [rNR34], a
.next:
    ld a, [wMusPos]
    inc a
    and 31
    ld [wMusPos], a
    ret

; Semitone A -> register value in D (high 3 bits) and E (low 8 bits).
NoteRegs:
    add a, a
    ld e, a
    ld d, 0
    ld hl, NoteFreq
    add hl, de
    ld a, [hl+]
    ld e, a
    ld d, [hl]
    ret

; Start the sound effect at HL. Entries: frames, sweep, envelope, low, high; 0 ends.
SfxPlay:
    ld a, l
    ld [wSfxPtrLo], a
    ld a, h
    ld [wSfxPtrHi], a
    ld a, 1
    ld [wSfxTimer], a
    ret

SfxTick:
    ld a, [wSfxPtrHi]
    and a
    ret z
    ld hl, wSfxTimer
    dec [hl]
    ret nz
    ld a, [wSfxPtrLo]
    ld l, a
    ld a, [wSfxPtrHi]
    ld h, a
    ld a, [hl+]
    and a
    jr nz, .play
    ld [wSfxPtrHi], a
    ret
.play:
    ld [wSfxTimer], a
    ld a, [hl+]
    ldh [rNR10], a
    ld a, $80
    ldh [rNR11], a
    ld a, [hl+]
    ldh [rNR12], a
    ld a, [hl+]
    ldh [rNR13], a
    ld a, [hl+]
    or $80
    ldh [rNR14], a
    ld a, l
    ld [wSfxPtrLo], a
    ld a, h
    ld [wSfxPtrHi], a
    ret

WaveShape:                      ; a soft triangle
    db $01, $23, $45, $67, $89, $AB, $CD, $EF, $FE, $DC, $BA, $98, $76, $54, $32, $10

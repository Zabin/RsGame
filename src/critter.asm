; critter.asm - the critters on each screen.
;
; Each screen has one or two, placed from the seed when the screen is built
; (tools/worldref.py critters() does the same steps). Like everything else on
; a screen they come back fresh each time the bunny walks in.
;
; Cuddle mode: they wander about, and a bump makes them giggle and hop with a
; heart. Nothing can hurt the bunny.
; Adventure mode: when the bunny comes close a critter stops and shows "!",
; then leaps at where the bunny was. A hop (A) jumps over it, and shots (B,
; combat.asm) calm it down: at 0 hit points it giggles and is a friend for the
; rest of the visit. A hit only knocks the bunny back and drops a carrot that
; can be picked up again once the bunny stops blinking (a BUBBLE skill takes
; the hit instead). There is no game over.

DEF CRIT_SIZE   EQU 10          ; X, Y, state, timer, dir, step X, step Y, face, HP, flash

DEF CR_NONE     EQU 0
DEF CR_WANDER   EQU 1
DEF CR_HAPPY    EQU 2           ; cuddle: giggling after a bump
DEF CR_WARN     EQU 3           ; adventure: stopped, showing "!"
DEF CR_LEAP     EQU 4           ; adventure: leaping at the bunny
DEF CR_REST     EQU 5           ; a pause before wandering again
DEF CR_DIZZY    EQU 6           ; adventure: hurt by THORNS, upside down

DEF HAPPY_LEN   EQU 48
DEF HAPPY_REST  EQU 30
DEF WARN_LEN    EQU 40
DEF LEAP_LEN    EQU 16
DEF DIZZY_LEN   EQU 120
DEF START_REST  EQU 60          ; adventure: a pause when the bunny walks in
DEF SPOT_RANGE  EQU 40          ; how close the bunny can come before a warning
DEF HUG_RANGE   EQU 12
DEF HIT_RANGE   EQU 10
DEF BLINK_LEN   EQU 60
DEF KNOCK_LEN   EQU 8

; ---------------------------------------------------------------- placing

; Place the current screen's critters (after the blocks are built).
GenCritters:
    ld hl, wCritters
    ld bc, MAX_CRITTERS * CRIT_SIZE
    xor a
    call MemFill
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    ld d, SALT_CRITTER
    call RngFor
    call Rand
    and 1
    inc a
    ld [wCritCount], a
    xor a
    ld [wCIdx], a
.next:
    call Rand
    ld e, 80
    call ModE
.try:
    ld c, a
    call CritterCellOk
    jr c, .ok
    ld a, c
    inc a
    cp 80
    jr c, .try
    xor a
    jr .try
.ok:
    ld a, [wCIdx]
    ld e, a
    ld d, 0
    ld hl, wCritCell
    add hl, de
    ld [hl], c
    ld a, c
    call CellRowCol
    swap a                      ; x = column * 16
    ld d, a
    ld a, b
    swap a                      ; y = row * 16
    ld e, a
    call CritterPtr
    ld [hl], d
    inc hl
    ld [hl], e
    ld a, [wCIdx]
    inc a
    ld [wCIdx], a
    ld b, a
    ld a, [wCritCount]
    cp b
    jr nz, .next
    ret

; Block number A into row B and column A.
CellRowCol:
    ld b, 0
.loop:
    cp 10
    ret c
    sub 10
    inc b
    jr .loop

; Carry set if a critter may start on block C: walkable, not on the screen's
; edge, and not where an earlier critter starts. Keeps C.
CritterCellOk:
    ld a, c
    call CellRowCol
    cp 1
    jr c, .no
    cp 9
    jr nc, .no
    ld a, b
    cp 1
    jr c, .no
    cp 7
    jr nc, .no
    ld e, c
    ld d, 0
    ld hl, wCells
    add hl, de
    ld a, [hl]
    cp 2
    jr nc, .no
    ld a, [wCIdx]
    and a
    jr z, .yes
    ld b, a
    ld hl, wCritCell
.taken:
    ld a, [hl+]
    cp c
    jr z, .no
    dec b
    jr nz, .taken
.yes:
    scf
    ret
.no:
    and a
    ret

; Wake the critters up as the bunny walks in, and clear any bump.
StartCritters:
    call StartCombat
    xor a
    ld [wKnock], a
    ld [wDropHere], a
    ld [wBlink], a
    ld a, [wTier]
    ld e, a
    ld d, 0
    ld hl, CritterHP
    add hl, de
    ld b, [hl]                  ; B = hit points in Adventure
    ld a, [wMode]
    and a
    jr z, .hp
    push bc                     ; calmed here not long ago: still friends
    ld hl, wFriendCount
    call FindPair
    pop bc
    jr nc, .hp
    ld b, 0
    ld a, 1
    ld [wFriendDone], a
.hp:
    ld hl, wCritters + 2        ; state of the first one
    ld a, [wCritCount]
    ld c, a
.loop:
    ld a, [wMode]
    and a
    jr z, .calm
    ld a, b
    and a
    jr z, .calm
    ld a, CR_REST
    ld d, START_REST
    ld e, b
    jr .set
.calm:                          ; Cuddle, or friends: no hit points
    ld a, CR_WANDER
    ld d, 0
    ld e, 0
.set:
    ld [hl+], a                 ; state
    ld a, d
    ld [hl+], a                 ; timer
    push de
    ld de, 4
    add hl, de
    pop de
    ld a, e
    ld [hl+], a                 ; HP
    xor a
    ld [hl+], a                 ; flash
    inc hl                      ; on to the next one's state
    inc hl
    dec c
    jr nz, .loop
    ret

; ---------------------------------------------------------------- records

; HL = the record of critter wCIdx. Keeps BC, DE.
CritterPtr:
    push de
    ld a, [wCIdx]
    ld e, a
    add a, a
    add a, a
    add a, e
    add a, a                    ; x10
    ld e, a
    ld d, 0
    ld hl, wCritters
    add hl, de
    pop de
    ret

CritterLoad:
    call CritterPtr
    ld d, h
    ld e, l
    ld hl, wCX
    ld bc, CRIT_SIZE
    jp MemCopy

CritterStore:
    call CritterPtr
    ld de, wCX
    ld bc, CRIT_SIZE
    jp MemCopy

; ---------------------------------------------------------------- moving

; Move whatever has its X, Y at HL by (D, E), signed. Carry set, and no move,
; if that would leave the screen or put its feet on an obstacle.
StepAt:
    push hl
    ld a, [hl+]
    ld b, d
    ld c, EDGE_RIGHT
    call StepCoord
    jr c, .no
    ld d, a
    ld a, [hl]
    ld b, e
    ld c, EDGE_DOWN
    call StepCoord
    jr c, .no
    ld c, a
    ld b, d
    call Blocked
    jr c, .no
    pop hl
    ld a, b
    ld [hl+], a
    ld [hl], c
    and a
    ret
.no:
    pop hl
    scf
    ret

; A = A + B (B signed). Carry set if that goes below 0 or above C.
StepCoord:
    bit 7, b
    jr nz, .neg
    add a, b
    cp c
    jr c, .ok
    jr z, .ok
    scf
    ret
.ok:
    and a
    ret
.neg:
    add a, b
    ccf
    ret

CritterStep:
    ld hl, wCX
    jp StepAt

; A = |A - B|
AbsDiff:
    sub b
    ret nc
    cpl
    inc a
    ret

; Carry set if the bunny is less than E pixels from the critter on both axes.
BunnyWithin:
    ld a, [wCX]
    ld b, a
    ld a, [wPlayerX]
    call AbsDiff
    cp e
    ret nc
    ld a, [wCY]
    ld b, a
    ld a, [wPlayerY]
    call AbsDiff
    cp e
    ret

FaceBunny:
    ld a, [wCX]
    ld b, a
    ld a, [wPlayerX]
    cp b
    ld a, 0
    jr nc, .set
    inc a
.set:
    ld [wCFace], a
    ret

; A = 2, -2 or 0: a leap step from B toward A.
LeapStep:
    sub b
    jr z, .zero
    jr c, .neg
    cp 4
    jr c, .zero
    ld a, 2
    ret
.neg:
    cp $FD
    jr nc, .zero
    ld a, $FE
    ret
.zero:
    xor a
    ret

; Wandering: x and y steps for directions right, left, down, up, stay.
DirSteps:
    db 1, 0, $FF, 0, 0, 1, 0, $FF, 0, 0

; ---------------------------------------------------------------- thinking

ThinkCritters:
    xor a
    ld [wCIdx], a
.loop:
    ld a, [wCritCount]
    ld b, a
    ld a, [wCIdx]
    cp b
    ret nc
    call CritterLoad
    ld hl, wCFlash
    ld a, [hl]
    and a
    jr z, .think
    dec [hl]
.think:
    call CritterThink
    call CritterStore
    ld hl, wCIdx
    inc [hl]
    jr .loop

CritterThink:
    ld a, [wCState]
    cp CR_WANDER
    jr z, CrWander
    cp CR_HAPPY
    jp z, CrHappy
    cp CR_WARN
    jp z, CrWarn
    cp CR_LEAP
    jp z, CrLeap
    cp CR_REST
    jp z, CrRest
    cp CR_DIZZY
    jp z, CrDizzy
    ret

CrWander:
    ld a, [wMode]
    and a
    jr z, .cuddle
    ld a, [wCHP]                ; calmed in Adventure: a friend now
    and a
    jr nz, .adventure
.cuddle:
    ld e, HUG_RANGE             ; cuddle: a bump makes it happy
    call BunnyWithin
    jr nc, .walk
    ld a, CR_HAPPY
    ld [wCState], a
    ld a, HAPPY_LEN
    ld [wCTimer], a
    call FaceBunny
    ld hl, SfxGiggle
    jp SfxPlay
.adventure:
    ld e, SPOT_RANGE            ; adventure: too close, so warn first
    call BunnyWithin
    jr nc, .walk
    ld a, CR_WARN
    ld [wCState], a
    ld a, WARN_LEN
    ld [wCTimer], a
    call FaceBunny
    ld hl, SfxWarn
    jp SfxPlay
.walk:
    ld a, [wCTimer]
    and a
    jr nz, .go
    call Rand                   ; time for a new direction
    and 31
    add a, 24
    ld [wCTimer], a
    call Rand
    and 7
    cp 4
    jr c, .dir
    ld a, 4                     ; stay put for a while
.dir:
    ld [wCDir], a
    cp 2
    jr nc, .go
    ld [wCFace], a
.go:
    ld hl, wCTimer
    dec [hl]
    ld a, [wFrame]
    and 1
    ret nz                      ; one pixel every other frame
    ld a, [wCDir]
    add a, a
    ld e, a
    ld d, 0
    ld hl, DirSteps
    add hl, de
    ld a, [hl+]
    ld d, a
    ld e, [hl]
    call CritterStep
    ret nc
    xor a                       ; bumped into something: turn next frame
    ld [wCTimer], a
    ret

CrHappy:
    ld hl, wCTimer
    dec [hl]
    ret nz
    ld a, CR_REST
    ld [wCState], a
    ld a, HAPPY_REST
    ld [wCTimer], a
    ret

CrWarn:
    ld hl, wCTimer
    dec [hl]
    ret nz
    ld a, [wCX]                 ; leap at where the bunny is now
    ld b, a
    ld a, [wPlayerX]
    call LeapStep
    ld [wCSX], a
    ld a, [wCY]
    ld b, a
    ld a, [wPlayerY]
    call LeapStep
    ld [wCSY], a
    call FaceBunny
    ld a, CR_LEAP
    ld [wCState], a
    ld a, LEAP_LEN
    ld [wCTimer], a
    ret

CrLeap:
    ld a, [wCSX]                ; x and y apart, so a wall stops only one
    ld d, a
    ld e, 0
    call CritterStep
    ld a, [wCSY]
    ld e, a
    ld d, 0
    call CritterStep
    call TryHit
    ld hl, wCTimer
    dec [hl]
    ret nz
    ; fall through
ToRest:
    ld a, CR_REST
    ld [wCState], a
    ld a, [wTier]
    ld e, a
    ld d, 0
    ld hl, RestByTier
    add hl, de
    ld a, [hl]
    ld [wCTimer], a
    ret

CrRest:
CrDizzy:
    ld hl, wCTimer
    dec [hl]
    ret nz
    ld a, CR_WANDER
    ld [wCState], a
    ret                         ; the timer is 0: it picks a direction

; A leaping critter that lands on the bunny bumps it.
TryHit:
    ld a, [wHop]
    and a
    ret nz                      ; hopping over it
    ld a, [wBlink]
    and a
    ret nz                      ; still blinking from the last bump
    ld e, HIT_RANGE
    call BunnyWithin
    ret nc
    ; THORNS: it hurts the critter that leapt (more with BIG SEED)
    ld c, SK_THORNS
    call Rank
    and a
    jr z, .bubble
    ld b, a
    ld c, SK_BIG
    call Rank
    add a, b
    ld b, a
    ld hl, wCX
    call HurtCritter
    ld a, [wCHP]
    and a
    jr z, .bubble               ; calmed: it is happy now
    ld a, CR_DIZZY
    ld [wCState], a
    ld a, DIZZY_LEN
    ld [wCTimer], a
.bubble:
    ld a, [wBubbles]            ; BUBBLE: the bubble takes the hit
    and a
    jr z, .bump
    dec a
    ld [wBubbles], a
    ld a, BUBBLE_BLINK
    ld [wBlink], a
    ld a, 1
    ld [wHudDirty], a
    ld hl, SfxPop
    call SfxPlay
    jr .after
.bump:
    ld a, [wCSX]                ; knocked back the way the critter went
    ld [wKnockSX], a
    ld b, a
    ld a, [wCSY]
    ld [wKnockSY], a
    or b
    jr nz, .dir
    ld a, [wCFace]
    and a
    ld a, 2
    jr z, .side
    ld a, $FE
.side:
    ld [wKnockSX], a
.dir:
    ld a, KNOCK_LEN
    ld [wKnock], a
    ld a, BLINK_LEN
    ld [wBlink], a
    ld hl, SfxOuch
    call SfxPlay
    call DropCarrot
.after:
    ld a, [wCState]
    cp CR_LEAP
    ret nz                      ; THORNS made it dizzy or happy
    jp ToRest

; Drop a carrot where the bunny is (one at a time, and only if it has some).
DropCarrot:
    ld a, [wDropHere]
    and a
    ret nz
    ld a, [wCarrotsHi]
    ld b, a
    ld a, [wCarrotsLo]
    or b
    ret z
    ld a, [wCarrotsLo]
    sub 1
    daa
    ld [wCarrotsLo], a
    ld a, [wCarrotsHi]
    sbc a, 0
    daa
    ld [wCarrotsHi], a
    ld a, 1
    ld [wHudDirty], a
    ld [wDropHere], a
    ld a, [wPlayerX]
    ld [wDropX], a
    ld a, [wPlayerY]
    ld [wDropY], a
    ret

; ---------------------------------------------------------------- drawing

DrawCritters:
    ld hl, ShadowOAM + 24       ; hide all critters and icons first
    ld b, 6
    xor a
.hide:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .hide
    ld [wCIdx], a
.loop:
    ld a, [wCritCount]
    ld b, a
    ld a, [wCIdx]
    cp b
    ret nc
    call CritterLoad
    call DrawCritter
    ld hl, wCIdx
    inc [hl]
    jr .loop

DrawCritter:
    ld a, [wCIdx]
    add a, a
    add a, a
    add a, a
    add a, 24
    ld l, a
    ld h, HIGH(ShadowOAM)
    ld a, [wCFlash]             ; hit by a shot: flicker
    and 2
    ret nz
    ld d, 0                     ; how high it is off the ground
    ld a, [wCState]
    cp CR_LEAP
    jr nz, .notleap
    ld a, [wCTimer]
    jr .lift
.notleap:
    cp CR_HAPPY
    jr nz, .nolift
    ld a, [wCTimer]
    and 15
.lift:
    push hl
    ld e, a
    ld hl, HopHeight
    add hl, de
    ld d, [hl]
    pop hl
.nolift:
    ld a, [wCY]
    add a, 16
    sub d
    ld c, a
    ld a, [wCX]
    add a, 8
    ld b, a
    ld a, SPR_CRITTER           ; tiles: the loaded biome's critter, two frames
    ld d, a
    ld a, [wCState]
    cp CR_WANDER
    jr z, .walking
    cp CR_LEAP
    jr nz, .frame
.walking:
    ld a, [wFrame]
    and 8
    jr z, .frame
    ld a, d
    add a, 4
    ld d, a
.frame:
    ld e, $12                   ; palette 2 / OBP1
    ld a, [wCFace]
    and a
    jr z, .noflip
    ld e, $32                   ; mirrored
.noflip:
    ld a, [wCState]
    cp CR_DIZZY
    jr nz, .draw
    ld a, e
    or $40                      ; upside down: tumbling
    ld e, a
.draw:
    push bc
    call TwoObjects
    pop bc
    ; the icon over it
    ld a, [wCIdx]
    add a, a
    add a, a
    add a, 40
    ld l, a
    ld h, HIGH(ShadowOAM)
    ld a, [wCState]
    cp CR_HAPPY
    jr z, .heart
    cp CR_WARN
    jr z, .warn
    cp CR_DIZZY
    jr z, .star
    ret
.heart:                         ; floats up as it goes
    ld a, [wCTimer]
    srl a
    srl a
    ld d, a
    ld a, c
    sub 28
    jr c, .top
    add a, d
    cp 16
    jr nc, .high
.top:
    ld a, 16                    ; not above the top of the screen
.high:
    ld c, a
    ld d, SPR_HEART
    jr .icon
.warn:                          ; blinks
    ld a, [wCTimer]
    and 4
    ret z
    ld a, c
    sub 14
    ld c, a
    ld d, SPR_WARN
    jr .icon
.star:                          ; wobbles
    ld a, c
    sub 12
    ld c, a
    ld a, [wFrame]
    and 8
    rrca
    add a, b
    ld b, a
    ld d, SPR_STAR
.icon:
    ld a, c
    ld [hl+], a
    ld a, b
    add a, 4
    ld [hl+], a
    ld a, d
    ld [hl+], a
    ld a, $13                   ; palette 3 / OBP1
    ld [hl], a
    ret

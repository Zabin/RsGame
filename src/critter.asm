; critter.asm - the critters on each screen.
;
; Each screen has one or two, placed from the seed when the screen is built
; (tools/worldref.py critters() does the same steps). Like everything else on
; a screen they come back fresh each time the bunny walks in.
;
; Cuddle mode: they wander about, and a bump makes them giggle and hop with a
; heart; then they follow the bunny in a line, and hop when it hops, until it
; leaves the screen. Nothing can hurt the bunny.
; Adventure mode: when the bunny comes close a critter stops and shows "!",
; then leaps at where the bunny was. A hop (A) jumps over it, and shots (B,
; combat.asm) calm it down: at 0 hit points it giggles and is a friend for the
; rest of the visit. A hit only knocks the bunny back and drops a carrot that
; can be picked up again once the bunny stops blinking (a BUBBLE skill takes
; the hit instead). There is no game over.
; Each biome's critter has its own habit (Habit): chicks hop about, crabs only
; go sideways, hedgehogs curl up after a leap, goats leap further, frogs twice
; (the second time the same way), cats creep closer before they warn, bats fly
; over obstacles, tortoises' shells stop shots from the front, mice run away and
; then turn. Whatever the habit, the first leap always comes after the "!".
; Some rooms far from home hold one sleepy giant instead (wGiant): 32x32, its
; record's X, Y the 16x16 box in its middle. Calmed, it falls asleep.

DEF CRIT_SIZE   EQU 10          ; X, Y, state, timer, dir, step X, step Y, face, HP, flash

DEF CR_NONE     EQU 0
DEF CR_WANDER   EQU 1
DEF CR_HAPPY    EQU 2           ; cuddle: giggling after a bump
DEF CR_WARN     EQU 3           ; adventure: stopped, showing "!"
DEF CR_LEAP     EQU 4           ; adventure: leaping at the bunny
DEF CR_REST     EQU 5           ; a pause before wandering again
DEF CR_DIZZY    EQU 6           ; adventure: hurt by THORNS, upside down
DEF CR_FOLLOW   EQU 7           ; a friend: follows the bunny in a line

DEF CR_PEEK     EQU 8           ; cuddle: behind a bush, its ears showing
DEF CR_FLEE     EQU 9           ; adventure: a mouse running away, about to turn
DEF CR_SLEEP    EQU 10          ; adventure: a calmed giant, asleep

DEF PEEK_RANGE  EQU 30
DEF HAPPY_LEN   EQU 48
DEF WARN_LEN    EQU 40
DEF LEAP_LEN    EQU 16
DEF DIZZY_LEN   EQU 120
DEF START_REST  EQU 60          ; adventure: a pause when the bunny walks in
DEF SPOT_RANGE  EQU 40          ; how close the bunny can come before a warning
DEF HUG_RANGE   EQU 12
DEF HIT_RANGE   EQU 10
DEF BLINK_LEN   EQU 60
DEF KNOCK_LEN   EQU 8
DEF SQUISH_LEN  EQU 10          ; adventure: frames a calmed critter is squished flat
DEF FOLLOW_GAP  EQU 16          ; trail steps between friends in the line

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
    ld a, [wGiant]
    and a
    jr z, .normal
    ld [wCritCount], a          ; one, in the middle
    ld a, GIANT_CELL
    ld [wCritCell], a
    ld a, 72
    ld [wCritters], a
    ld a, 56
    ld [wCritters + 1], a
    ret
.normal:
    ld a, [wUnder]
    and a
    jr z, .salt
    ld d, SALT_DEEP_CRITTER
.salt:
    call RngFor
    call Rand
    and 1
    inc a
    ld [wCritCount], a
    ld a, [wUnder]              ; three in a room below
    and a
    jr z, .count
    ld a, DEEP_CRITTERS
    ld [wCritCount], a
.count:
    call PickGuests             ; at home: the family garden's visitors, if any
    ld a, [wGuestN]
    and a
    jr z, .own
    ld [wCritCount], a
.own:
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
    jp nz, .next
    ; fall through

; Cuddle: on about 1 screen in PEEK_ODDS (never home) one more critter hides
; behind an obstacle with open ground above it. Mirrors worldref.peek().
GenPeek:
    xor a
    ld [wPeekHere], a
    ld a, [wMode]
    ld b, a
    ld a, [wUnder]
    or b
    ld b, a
    ld a, [wIsHome]
    or b
    ret nz
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    ld d, SALT_PEEK
    call RngFor
    call Rand
    ld e, PEEK_ODDS
    call ModE
    and a
    ret nz
    call Rand
    ld e, 80
    call ModE
    ld c, a
    ld b, 80
.try:
    ld a, c
    cp 10
    jr c, .no
    ld e, a
    ld d, 0
    ld hl, wCells
    add hl, de
    ld a, [hl]
    cp 2
    jr c, .no
    ld de, $FFF6                ; the block above: -10
    add hl, de
    ld a, [hl]
    cp 2
    jr c, .here
.no:
    inc c
    ld a, c
    cp 80
    jr c, .inside
    ld c, 0
.inside:
    dec b
    jr nz, .try
    ret                         ; nothing to hide behind
.here:
    ld a, 1
    ld [wPeekHere], a
    ld a, [wCritCount]
    ld [wCIdx], a
    ld e, a
    inc a
    ld [wCritCount], a
    ld d, 0
    ld hl, wCritCell
    add hl, de
    ld [hl], c
    ld a, c
    call CellXY
    call CritterPtr
    ld [hl], d
    inc hl
    ld a, e
    sub 11                      ; its head over the top
    ld [hl], a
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
    ld a, [wUnder]              ; below: not within 2 blocks of the way up
    and a
    jr z, .far
    ld a, c
    call CellRowCol
    ld d, a
    ld a, [wBurrowX]
    swap a
    ld e, a
    ld a, d
    sub e
    jr nc, .dx
    cpl
    inc a
.dx:
    cp 3
    jr nc, .far
    ld a, [wBurrowY]
    swap a
    ld e, a
    ld a, b
    sub e
    jr nc, .dy
    cpl
    inc a
.dy:
    cp 3
    jr c, .no
.far:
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
    call ResetTrail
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
    call FriendList
    call FindPair
    pop bc
    jr c, .friends
    ld a, [wGiant]              ; a giant takes more calming
    and a
    jr z, .guests
    xor a
    ld c, GIANT_HP
.hps:
    add a, b
    dec c
    jr nz, .hps
    ld b, a
    jr .hp
.guests:
    ld a, [wGuestN]             ; visitors are friends already
    and a
    jr z, .hp
.friends:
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
    ld a, [wGiant]
    ld c, a
    ld a, b
    and a
    jr nz, .awake
    or c
    jr z, .awake
    ld a, CR_SLEEP              ; a giant calmed not long ago
    ld [wCritters + 2], a
.awake:
    ld a, [wPeekHere]
    and a
    ret z
    ld a, [wCritCount]
    dec a
    ld [wCIdx], a
    call CritterPtr
    inc hl
    inc hl
    ld [hl], CR_PEEK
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
    ld a, [wGiant]
    and a
    ld h, 24                    ; a giant keeps its big feet off the walls
    jr nz, .free
    ld a, [wBiome]
    cp CAVE
    jr nz, .walks
    ld a, [wUnder]              ; bats fly over obstacles (not in the thick walls below)
    ld h, a
    ld a, [wMode]
    xor 1
    or h
    ld h, 0
    jr z, .free
.walks:
    ld hl, wCX
    jp StepAt
.free:                          ; anywhere at least H pixels from the screen's edges
    ld a, h
    add a, a
    ld l, a
    ld a, [wCX]
    add a, d
    sub h
    ld b, a
    ld a, EDGE_RIGHT
    sub l
    cp b
    ret c
    ld a, [wCY]
    add a, e
    sub h
    ld c, a
    ld a, EDGE_DOWN
    sub l
    cp c
    ret c
    ld a, b
    add a, h
    ld [wCX], a
    ld a, c
    add a, h
    ld [wCY], a
    and a
    ret

; A = the biome whose habits critter wCIdx has, $FF for a giant. Keeps the rest.
Habit:
    ld a, [wGiant]
    and a
    ld a, $FF
    ret nz
    ld a, [wGuestN]
    and a
    ld a, [wBiome]
    ret z
    push hl
    push bc
    ld a, [wCIdx]
    ld c, a
    call GuestBiome
    pop bc
    pop hl
    ret

; A = 1, 0 or -1: the way from B to A.
SignTo:
    cp b
    ld a, 0
    ret z
    inc a
    ret nc
    ld a, $FF
    ret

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
    jp z, CrWander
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
    cp CR_FOLLOW
    jp z, CrFollow
    cp CR_FLEE
    jp z, CrFlee
    cp CR_PEEK
    ret nz                      ; (a giant asleep just sleeps)
    ; hiding: when the bunny comes up, out it pops
    ld e, PEEK_RANGE
    call BunnyWithin
    ret nc
CuddleBump:
    ld a, CR_HAPPY
    ld [wCState], a
    ld a, HAPPY_LEN
    ld [wCTimer], a
    call FaceBunny
    ld hl, SfxGiggle
    jp SfxPlay

; A calmed critter takes the next place in the line behind the bunny.
JoinLine:
    ld a, CR_FOLLOW
    ld [wCState], a
    ld hl, wFollowers
    ld a, [hl]
    inc [hl]
    ld [wCDir], a               ; its place in the line
    xor a
    ld [wCTimer], a
    ret

; Follow the bunny's trail, FOLLOW_GAP steps behind the one in front.
; Friends walk through anything (the trail is where the bunny could walk).
CrFollow:
    ld a, [wCDir]
    inc a
    ld b, a
    xor a
.gap:
    add a, FOLLOW_GAP
    dec b
    jr nz, .gap
    ld b, a
    ld a, [wTrailHead]
    sub b
    and TRAIL_LEN - 1
    add a, a
    ld e, a
    ld d, 0
    ld hl, wTrail
    add hl, de
    xor a
    ld [wCTimer], a             ; 1 if it moved (for the walking frames)
    ld a, [hl+]                 ; target x
    ld b, a
    ld a, [wCX]
    call FollowStep
    jr z, .y
    ld [wCX], a
    ld a, c                     ; face the way it went
    ld [wCFace], a
    ld a, 1
    ld [wCTimer], a
.y:
    ld b, [hl]
    ld a, [wCY]
    call FollowStep
    ret z
    ld [wCY], a
    ld a, 1
    ld [wCTimer], a
    ret

; A from now toward B: by 1, or 2 when far behind. Z if already there (or
; within a pixel); C = 0 moving right/down, 1 left/up.
FollowStep:
    cp b
    ret z
    jr c, .up
    ld c, 1
    dec a
    push af
    sub b
    cp 12
    jr c, .near1
    pop af
    dec a
    jr .done
.near1:
    pop af
.done:
    cp $FF                      ; NZ
    ret
.up:
    ld c, 0
    inc a
    push af
    ld d, a
    ld a, b
    sub d
    cp 12
    jr c, .near2
    pop af
    inc a
    jr .done
.near2:
    pop af
    jr .done

; The trail starts where the bunny is; no friends, no burst yet.
ResetTrail:
    xor a
    ld [wTrailHead], a
    ld [wFollowers], a
    ld [wBurstT], a
    ld hl, wTrail
    ld b, TRAIL_LEN
.fill:
    ld a, [wPlayerX]
    ld [hl+], a
    ld a, [wPlayerY]
    ld [hl+], a
    dec b
    jr nz, .fill
    ret

; Add the bunny's place to the trail when it has moved.
TrailTick:
    ld a, [wTrailHead]
    add a, a
    ld e, a
    ld d, 0
    ld hl, wTrail
    add hl, de
    ld a, [wPlayerX]
    cp [hl]
    jr nz, .add
    inc hl
    ld a, [wPlayerY]
    cp [hl]
    ret z
.add:
    ld a, [wTrailHead]
    inc a
    and TRAIL_LEN - 1
    ld [wTrailHead], a
    add a, a
    ld e, a
    ld d, 0
    ld hl, wTrail
    add hl, de
    ld a, [wPlayerX]
    ld [hl+], a
    ld a, [wPlayerY]
    ld [hl], a
    ret

CrWander:
    ld a, [wMode]
    and a
    jr z, .cuddle
    ld a, [wCHP]                ; calmed in Adventure: a friend, so it joins the line
    and a
    jp z, JoinLine
    jr .adventure
.cuddle:
    ld e, HUG_RANGE             ; cuddle: a bump makes it happy
    call BunnyWithin
    jp c, CuddleBump
    jp .walk
.adventure:
    call Habit                  ; adventure: too close, so warn first
    ld e, GIANT_SPOT
    cp $FF
    jr z, .see
    ld e, CAT_CREEP
    cp VILLAGE
    jr z, .see
    ld e, SPOT_RANGE
.see:
    ld a, [wLight]
    cp 2
    jr nz, .lit
    ld a, e
    sub NIGHT_LESS
    ld e, a
.lit:
    call BunnyWithin
    jr nc, .walk
    call Habit
    cp CASTLE
    jr z, .flee
    cp VILLAGE
    jp nz, ToWarn
    ld e, CAT_SPOT              ; a cat creeps closer first
    call BunnyWithin
    jp c, ToWarn
    call FaceBunny
    ld a, [wFrame]
    and 3
    ret nz
    call .away
    ld a, d                     ; the other way: toward the bunny
    cpl
    inc a
    ld d, a
    ld a, e
    cpl
    inc a
    ld e, a
    push de
    ld e, 0
    call CritterStep
    pop de
    ld d, 0
    jp CritterStep
.away:                          ; D, E = the way from the bunny to the critter
    ld a, [wPlayerY]
    ld b, a
    ld a, [wCY]
    call SignTo
    ld e, a
    ld a, [wPlayerX]
    ld b, a
    ld a, [wCX]
    call SignTo
    ld d, a
    ret
.flee:                          ; a mouse runs away first
    call .away
    ld a, d
    ld [wCSX], a
    ld a, e
    ld [wCSY], a
    ld a, CR_FLEE
    ld [wCState], a
    ld a, FLEE_LEN
    ld [wCTimer], a
    ret
.walk:
    call Dozing
    ret c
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
    ld b, a
    call Habit
    cp BEACH
    ld a, b
    jr nz, .way
    cp 4
    jr z, .way
    and 1                       ; crabs only go sideways
.way:
    ld [wCDir], a
    cp 2
    jr nc, .go
    ld [wCFace], a
.go:
    ld hl, wCTimer
    dec [hl]
    call Habit
    ld b, 0                     ; crabs scuttle: a pixel every frame
    cp BEACH
    jr z, .pace
    ld b, 3                     ; giants plod: every fourth
    cp $FF
    jr z, .pace
    ld b, 1                     ; the rest every other
.pace:
    ld a, [wFrame]
    and b
    ret nz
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
    ld a, [wGiant]
    and a
    jr z, .join
    ld a, CR_SLEEP              ; a giant falls asleep instead
    ld [wCState], a
    ret
.join:
    jp JoinLine                 ; calmed, or bumped in Cuddle: off to join the line

; Stop, and show "!".
ToWarn:
    ld a, CR_WARN
    ld [wCState], a
    ld a, [wGiant]
    and a
    ld a, WARN_LEN
    jr z, .len
    ld a, GIANT_WARN
.len:
    ld [wCTimer], a
    call FaceBunny
    ld hl, SfxWarn
    jp SfxPlay

; A mouse runs the way it set off, then turns on the bunny if it is still near.
CrFlee:
    ld a, [wCSX]
    ld d, a
    ld e, 0
    ld a, d                     ; facing where it runs
    rlca
    and 1
    ld [wCFace], a
    call CritterStep
    ld a, [wCSY]
    ld e, a
    ld d, 0
    call CritterStep
    ld hl, wCTimer
    dec [hl]
    ret nz
    ld e, FLEE_TURN
    call BunnyWithin
    jr c, ToWarn
    ld a, CR_WANDER
    ld [wCState], a
    ret

CrWarn:
    ld hl, wCTimer
    dec [hl]
    ld a, [wGiant]              ; a giant picks where to leap well before it does
    and a
    jr z, .quick
    ld a, [hl]
    cp GIANT_AIM
    jr z, .aim
    and a
    ret nz
    jr .leap
.quick:
    ld a, [hl]
    and a
    ret nz
    call .aim
.leap:
    ld a, CR_LEAP
    ld [wCState], a
    ld a, 1                     ; a frog has a second leap; a hedgehog will curl up
    ld [wCDir], a
    call Habit
    cp MOUNTAIN
    ld a, GOAT_LEAP
    jr z, .far
    ld a, LEAP_LEN
.far:
    ld [wCTimer], a
    ret
.aim:
    ld a, [wCX]                 ; at where the bunny is now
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
    call Habit
    cp BEACH
    ret nz
    xor a                       ; crabs leap sideways too
    ld [wCSY], a
    ld a, [wCSX]
    and a
    ret nz
    ld a, [wCFace]
    and a
    ld a, 2
    jr z, .side
    ld a, $FE
.side:
    ld [wCSX], a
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
    call Habit
    cp LAKE
    jr nz, ToRest
    ld hl, wCDir                ; a frog leaps once more, the same way
    ld a, [hl]
    and a
    jr z, ToRest
    ld [hl], 0
    ld a, LEAP_LEN
    ld [wCTimer], a
    ret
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
    ld a, [wGiant]
    and a
    jr z, .reach
    ld e, GIANT_HIT
.reach:
    call BunnyWithin
    ret nc
    ; THORNS: it hurts the critter that leapt
    ld c, SK_THORNS
    call Rank
    and a
    jr z, .bubble
    ld e, a
    ld d, 0
    ld hl, ThornsDamage
    add hl, de
    ld b, [hl]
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

; NC while a critter calmed in Adventure is still squished flat (keeps BC, DE, HL).
Squished:
    ld a, [wMode]
    and a
    scf
    ret z
    ld a, [wCTimer]
    cp HAPPY_LEN - SQUISH_LEN
    ret

DrawCritters:
    ld hl, ShadowOAM + 24       ; hide all critters and icons first
    ld b, 6
    call .hide
    ld hl, ShadowOAM + 120      ; (the third, below a burrow)
    ld b, 3
    call .hide
    ld hl, ShadowOAM + 140      ; (the rest of a giant)
    ld b, 2
    call .hide
    ld [wCIdx], a
    jr .loop
.hide:
    xor a
.h:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .h
    ret
.loop:
    ld a, [wCritCount]
    ld b, a
    ld a, [wCIdx]
    cp b
    jp nc, DrawBurst
    call CritterLoad
    call DrawCritter
    ld hl, wCIdx
    inc [hl]
    jr .loop

DrawCritter:
    ld a, [wCIdx]
    ld e, a
    ld d, 0
    ld hl, CritOam
    add hl, de
    ld l, [hl]
    ld h, HIGH(ShadowOAM)
    ld a, [wCFlash]             ; hit by a shot: flicker
    and 2
    ret nz
    ld a, [wGiant]
    and a
    jp nz, DrawGiant
    ld d, 0                     ; how high it is off the ground
    ld a, [wParty]              ; a party at home: they all hop, each in its own time
    and a
    jr z, .noparty
    ld a, [wCState]
    cp CR_WARN
    jr z, .noparty
    cp CR_LEAP
    jr z, .noparty
    ld a, [wCIdx]
    add a, a
    add a, a
    ld e, a
    ld a, [wFrame]
    add a, e
    and 15
    jp .lift
.noparty:
    call Dozing
    jp c, .nolift
    call Habit
    cp CAVE
    jr z, .flies
    cp MEADOW
    ld a, [wCState]
    jr nz, .grounded
    cp CR_WANDER                ; chicks hop about
    jr nz, .grounded
    ld a, [wCDir]
    cp 4
    jp z, .nolift
    ld a, [wCTimer]
    and 15
    ld e, a
    push hl
    ld hl, HopHeight
    add hl, de
    ld d, [hl]
    pop hl
    srl d
    jr .nolift
.flies:                         ; bats hover, unless they leap, follow or giggle
    ld a, [wCState]
    cp CR_LEAP
    jr z, .grounded
    cp CR_FOLLOW
    jr z, .grounded
    cp CR_PEEK
    jr z, .grounded
    cp CR_HAPPY
    jr z, .grounded
    ld d, 4
    ld a, [wFrame]
    and 16
    jr z, .nolift
    ld d, 6
    jr .nolift
.grounded:
    cp CR_LEAP
    jr nz, .notleap
    call Habit
    cp MOUNTAIN
    ld a, [wCTimer]
    jr nz, .lift
    cp GOAT_LEAP / 2            ; a goat's longer arc: up, along, down
    jr c, .updown
    ld e, a
    ld a, GOAT_LEAP
    sub e
.updown:
    cp 8
    jr c, .lift
    ld a, 8
    jr .lift
.notleap:
    cp CR_PEEK
    jr nz, .notpeek
    ld a, [wFrame]              ; its ears bob up and down
    and 32
    jr z, .nolift
    ld d, $FD
    jr .nolift
.notpeek:
    cp CR_FOLLOW
    jr nz, .nothop
    ld a, [wMode]               ; Cuddle: friends hop when the bunny does
    and a
    jr nz, .nolift
    ld a, [wHop]
    jr .lift
.nothop:
    cp CR_HAPPY
    jr nz, .nolift
    call Squished
    jr nc, .nolift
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
    ld a, [wGuestN]             ; a visitor has its own tiles
    and a
    jr z, .own
    ld a, [wCIdx]
    add a, a
    add a, a
    add a, a
    add a, GUEST_TILES
    ld d, a
.own:
    call Dozing
    jr c, .frame
    ld a, [wCState]
    cp CR_WANDER
    jr z, .walking
    cp CR_LEAP
    jr z, .walking
    cp CR_FOLLOW
    jr z, .follow
    cp CR_FLEE
    jr z, .walking
    cp CR_REST
    jr z, .rest
    cp CR_HAPPY
    jr nz, .frame
    call Squished               ; just calmed: squished flat for a moment
    jr c, .frame
    ld d, SPR_CRITTER + 8
    jr .frame
.rest:                          ; a hedgehog curled up after a leap
    call Habit
    cp FOREST
    jr nz, .frame
    ld a, [wCDir]
    and a
    jr z, .frame
    ld a, [wCTimer]
    cp CURL_OPEN
    jr c, .frame
    ld d, SPR_CRITTER + 8
    jr .frame
.follow:
    ld a, [wCTimer]             ; walks only while it moves
    and a
    jr z, .frame
.walking:
    ld a, [wFrame]
    and 8
    jr z, .frame
    ld a, d
    add a, 4
    ld d, a
.frame:
    ld e, $12                   ; palette 2 / OBP1
    ld a, [wGuestN]
    and a
    jr z, .pal
    push hl
    push bc
    ld a, [wCIdx]
    ld c, a
    ld b, 0
    ld hl, GuestAttrs
    add hl, bc
    ld e, [hl]
    pop bc
    pop hl
.pal:
    ld a, [wCFace]
    and a
    jr z, .noflip
    set 5, e                    ; mirrored
.noflip:
    ld a, [wCState]
    cp CR_PEEK
    jr nz, .infront
    set 7, e                    ; behind the bush
.infront:
    cp CR_DIZZY
    jr nz, .draw
    ld a, e
    or $40                      ; upside down: tumbling
    ld e, a
.draw:
    push bc
    call TwoObjects
    pop bc
    ; fall through

; The icon over it (B, C = where its left half is, as object x, y).
CritIcon:
    ld a, [wCIdx]
    ld e, a
    ld d, 0
    ld hl, IconOam
    add hl, de
    ld l, [hl]
    ld h, HIGH(ShadowOAM)
    ld a, [wCState]
    cp CR_HAPPY
    jr z, .heart
    cp CR_WARN
    jr z, .warn
    cp CR_DIZZY
    jr z, .star
    cp CR_SLEEP
    jr z, .zz
    call Dozing
    ret nc
.zz:
    ld a, [wFrame]              ; "Zz", now and then
    and 64
    ret z
    ld a, c
    sub 10
    ld [hl+], a
    ld a, b
    add a, 10
    ld [hl+], a
    ld a, SPR_ZZZ
    ld [hl+], a
    ld [hl], $14                ; palette 4 / OBP1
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

; A giant: 8 objects from the tiles GiantArt made (GIANT_TILES: two walking
; frames, then flat out).
DrawGiant:
    ld d, 0
    ld a, [wCState]
    cp CR_LEAP
    jr nz, .low
    ld a, [wCTimer]
    ld e, a
    ld hl, HopHeight
    add hl, de
    ld d, [hl]
.low:
    ld a, [wCY]                 ; its top row
    add a, 8
    sub d
    ld c, a
    ld a, [wCX]
    ld b, a
    ld d, GIANT_TILES
    ld a, [wCState]
    cp CR_SLEEP
    jr z, .flat
    cp CR_HAPPY
    jr z, .flat
    cp CR_WANDER
    jr z, .walk
    cp CR_LEAP
    jr nz, .frame
.walk:
    ld a, [wFrame]
    and 16
    jr z, .frame
    ld d, GIANT_TILES + 16
    jr .frame
.flat:
    ld d, GIANT_TILES + 32
.frame:
    ld e, 0                     ; E = object 0-7, down each column in turn
.object:
    push de
    ld d, 0
    ld hl, GiantOam
    add hl, de
    ld l, [hl]
    ld h, HIGH(ShadowOAM)
    ld a, e                     ; y
    and 1
    swap a
    add a, c
    ld [hl+], a
    ld a, e                     ; x: the columns run backwards when mirrored
    and 6
    ld d, a
    ld a, [wCFace]
    and a
    ld a, d
    jr z, .right
    ld a, 6
    sub d
.right:
    add a, a
    add a, a
    add a, b
    ld [hl+], a
    pop de
    ld a, e
    add a, a
    add a, d
    ld [hl+], a
    ld a, [wCFace]
    and a
    ld a, $12
    jr z, .attr
    ld a, $32
.attr:
    ld [hl], a
    inc e
    ld a, e
    cp 8
    jr nz, .object
    ld a, b
    add a, 8
    ld b, a
    jp CritIcon

GiantOam:
    db 24, 28, 32, 36, 120, 124, 140, 144

; The biome's critter at twice the size into GIANT_TILES (LCD off): 3 frames.
GiantArt:
    ld a, [wBiome]
    add a, HIGH(CritterTiles)
    ld h, a
    ld l, LOW(CritterTiles)
    ld de, $8000 + GIANT_TILES * 16
    ld c, 6                     ; 16-row columns, left and right of each frame
.column:
    push hl
    ld b, 0                     ; its left half, then its right
    call .half
    pop hl
    ld b, 1
    call .half
    dec c
    jr nz, .column
    ret
.half:
    push bc
    ld c, 16
.row:                           ; every row goes in twice
    call .bytes
    dec hl
    dec hl
    call .bytes
    dec c
    jr nz, .row
    pop bc
    ret
.bytes:                         ; two bytes at HL, half B of each doubled, to DE
    call .byte
.byte:
    ld a, [hl+]
    push hl
    bit 0, b
    jr nz, .low
    swap a
.low:
    and $0F
    push de
    ld e, a
    ld d, 0
    ld hl, Doubled
    add hl, de
    ld a, [hl]
    pop de
    pop hl
    ld [de], a
    inc de
    ret

; Four pixels as eight.
Doubled:
    db $00, $03, $0C, $0F, $30, $33, $3C, $3F, $C0, $C3, $CC, $CF, $F0, $F3, $FC, $FF

; Where each critter and its icon go in the sprite table (the third one,
; only in a room below a burrow, sits after the star burst).
CritOam:
    db 24, 32, 120
IconOam:
    db 40, 44, 128

; ---------------------------------------------------------------- star burst

DEF BURST_LEN   EQU 16
DEF BURST_STARS EQU 6

; Six little stars fly out from where a critter calmed (objects 24-29).
DrawBurst:
    ld hl, ShadowOAM + 24 * 4
    ld a, [wBurstT]
    and a
    jr nz, .show
    ld b, BURST_STARS
.hide:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .hide
    ret
.show:
    dec a
    ld [wBurstT], a
    ld b, a                     ; frames gone by: BURST_LEN - 1 - T
    ld a, BURST_LEN - 1
    sub b
    ld c, a                     ; x12 bytes of offsets per frame
    add a, a
    add a, c
    add a, a
    add a, a
    ld e, a
    ld d, 0
    push hl
    ld hl, BurstOffsets
    add hl, de
    ld d, h
    ld e, l
    pop hl
    ld b, BURST_STARS
.star:
    ld a, [de]                  ; y offset
    inc de
    ld c, a
    ld a, [wBurstY]
    add a, c
    ld [hl+], a
    ld a, [de]                  ; x offset
    inc de
    ld c, a
    ld a, [wBurstX]
    add a, c
    ld [hl+], a
    ld a, SPR_STAR
    ld [hl+], a
    ld a, $13                   ; palette 3 / OBP1
    ld [hl+], a
    dec b
    jr nz, .star
    ret

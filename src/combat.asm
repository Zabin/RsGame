; combat.asm - Adventure mode's shots, weapons and growth.
;
; B (held) fires the current weapon the way the bunny last walked (8 ways).
; Shots calm critters down: each has a few hit points by the screen's tier,
; and at 0 it giggles and becomes a friend for the rest of the visit, which
; gives stars. Stars make levels, and each level gives a skill point for the
; tree (tree.asm), where the WEAPON branch holds three ways to shoot: PUFF (a
; short, wide burst), FIZZ (fast and wobbly) and ACORN (slow, far, strong).
; Until one is learnt the bunny has its bubble wand. Some screens have a
; balloon; popping it drops a gift of stars. Every number lives in
; tools/balance.py.
; Nothing here runs in Cuddle mode.

DEF SHOT_SIZE   EQU 6           ; x, y (centre), vx, vy, life, flags
DEF SF_HIT0     EQU 0           ; flags: already went through critter 0 / 1
DEF SF_HIT1     EQU 1
DEF SF_PIERCE   EQU 2
DEF SF_FAST     EQU 3
DEF SF_WOBBLE   EQU 4           ; only in FlagTable: turn each shot a little

DEF BAL_NONE    EQU 0
DEF BAL_FLY     EQU 1
DEF BAL_POP     EQU 2
DEF BAL_CAPSULE EQU 3
DEF POP_LEN     EQU 12
DEF FLASH_LEN   EQU 8
DEF LVL_FLASH   EQU 90

DEF SK_PUFF     EQU 0
DEF SK_FIZZ     EQU 1
DEF SK_ACORN    EQU 2
DEF SK_BUBBLE   EQU 3
DEF SK_MEND     EQU 4
DEF SK_THORNS   EQU 5
DEF SK_ZOOM     EQU 6
DEF SK_HOP      EQU 7
DEF SK_MAGNET   EQU 8

; A = the rank of skill C (0 in Cuddle mode, where skills do nothing).
; Keeps BC, DE.
Rank:
    ld a, [wMode]
    and a
    ret z
    push hl
    ld a, c
    ld l, a
    ld h, 0
    push de
    ld de, wRanks
    add hl, de
    pop de
    ld a, [hl]
    pop hl
    ret

; A fresh start for a world: level 1, nothing learnt, the seed shooter.
ResetGrowth:
    ld hl, wLevel
    ld bc, wGrowthEnd - wLevel
    xor a
    call MemFill
    ld a, 1
    ld [wLevel], a
    xor a
    ld [wBubbles], a
    ret

; On entering a screen (both modes): no shots, the tier, the balloon.
; A = the larger distance from screen (0, 0), around the wrap.
HowFar:
    ld a, [wRegionX]
    call .dist
    ld b, a
    ld a, [wRegionY]
    call .dist
    cp b
    ret nc
    ld a, b
    ret
.dist:                          ; |A| as a signed screen number
    bit 7, a
    ret z
    cpl
    inc a
    ret

StartCombat:
    ld hl, wShots
    ld bc, MAX_SHOTS * SHOT_SIZE
    xor a
    call MemFill
    xor a
    ld [wFireCD], a
    ld [wBalState], a
    ld [wHopSub], a
    ld [wFriendDone], a
    call HowFar                 ; the tier grows with the distance from home
    ld b, 0
.div:
    cp TIER_STEP
    jr c, .divided
    sub TIER_STEP
    inc b
    jr .div
.divided:
    ld a, [wUnder]              ; a room below: DEEP_TIERS tougher
    and a
    ld a, b
    jr z, .cap
    add a, DEEP_TIERS
.cap:
    cp NUM_TIERS
    jr c, .tier
    ld a, NUM_TIERS - 1
.tier:
    ld [wTier], a
    ; a balloon, only in Adventure, never below, and while the carrot is still here
    ld a, [wMode]
    and a
    ret z
    ld a, [wUnder]
    and a
    ret nz
    ld a, [wCarrotHere]
    and a
    ret z
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    ld d, SALT_BALLOON
    call RngFor
    call Rand
    ld e, BALLOON_ODDS
    call ModE
    and a
    ret nz
    call Rand
    ld e, 3
    call ModE
    inc a
    ld [wBalType], a
    call Rand
    and 127
    add a, 16
    ld [wBalX], a
    ld a, EDGE_DOWN
    ld [wBalY], a
    ld a, BALLOON_DELAY
    ld [wBalTimer], a
    ld a, BAL_FLY
    ld [wBalState], a
    ret

; ---------------------------------------------------------------- each frame

; Called from PlayUpdate in Adventure mode, after walking.
CombatTick:
    ; aim: the d-pad held now (a pair that makes no sense keeps the old aim)
    ld a, [wKnock]
    and a
    jr nz, .noaim
    ld a, [wJoyHeld]
    swap a
    and $0F
    ld e, a
    ld d, 0
    ld hl, AimTable
    add hl, de
    ld a, [hl]
    cp $FF
    jr z, .noaim
    ld [wAim], a
.noaim:
    ld hl, wFireCD
    ld a, [hl]
    and a
    jr z, .ready
    dec [hl]
    jr .shots
.ready:
    ld a, [wKnock]
    and a
    jr nz, .shots
    ld a, [wJoyHeld]
    and PAD_B
    call nz, FireVolley
.shots:
    call ShotsTick
    call BalloonTick
    call MendTick
    call FriendTick
    call MagnetTick
    ld hl, wLvlFlash
    ld a, [hl]
    and a
    ret z
    dec [hl]
    ret

; DE = weapon * 4 + its rank (the wand is 0): an index into the weapon
; tables build.py makes from tools/balance.py.
WeaponSlot:
    ld a, [wWeapon]
    and a
    jr z, .wand
    ld e, a
    ld d, 0
    ld hl, wRanks - 1
    add hl, de
    ld a, e
    add a, a
    add a, a
    add a, [hl]
.wand:
    ld e, a
    ld d, 0
    ret

; A = the damage one shot does now.
ShotDamage:
    call WeaponSlot
    ld hl, DamageTable
    add hl, de
    ld a, [hl]
    ret

; One volley of the current weapon.
FireVolley:
    call WeaponSlot
    ld hl, FireCdTable
    add hl, de
    ld a, [hl]
    ld [wFireCD], a
    ld hl, LifeTable
    add hl, de
    ld a, [hl]
    ld [wTmp], a                ; life
    ld hl, FlagTable
    add hl, de
    ld a, [hl]
    ld [wTmp + 1], a            ; flags
    ld hl, VolleyTable          ; its directions, as offsets ending in $80
    add hl, de
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a
.each:
    ld a, [hl+]
    cp $80
    jr z, .sound
    push hl
    ld b, a
    ld a, [wTmp + 1]            ; wobble: a sixteenth either way, in turn
    bit SF_WOBBLE, a
    jr z, .aim
    ld hl, wWobble
    inc [hl]
    ld a, [hl]
    and 15
    ld e, a
    ld d, 0
    ld hl, WobbleTable
    add hl, de
    ld a, [hl]
    add a, b
    ld b, a
.aim:
    ld a, [wAim]
    add a, a
    add a, b
    and 15
    call SpawnShot
    pop hl
    jr .each
.sound:
    ld a, $81                   ; a little puff on the noise channel
    ldh [rNR42], a
    ld a, $31
    ldh [rNR43], a
    ld a, $80
    ldh [rNR44], a
    ret

; A new shot going in direction A (0-15), if a slot is free.
SpawnShot:
    add a, a
    ld e, a
    ld d, 0
    ld hl, ShotVel
    add hl, de
    ld b, [hl]                  ; vx
    inc hl
    ld c, [hl]                  ; vy
    ld hl, wShots + 4           ; life of the first
    ld d, MAX_SHOTS
.find:
    ld a, [hl]
    and a
    jr z, .free
    ld a, l
    add a, SHOT_SIZE
    ld l, a
    ld a, h
    adc a, 0
    ld h, a
    dec d
    jr nz, .find
    ret
.free:
    ld a, [wTmp]
    ld [hl+], a                 ; life
    ld a, [wTmp + 1]
    ld [hl], a                  ; flags
    dec hl
    dec hl
    ld [hl], c                  ; vy
    dec hl
    ld [hl], b                  ; vx
    dec hl
    ld a, [wPlayerY]
    add a, 8
    ld [hl], a                  ; y
    dec hl
    ld a, [wPlayerX]
    add a, 8
    ld [hl], a                  ; x
    ret

; Move every shot and see what it hits.
ShotsTick:
    xor a
    ld [wTmp + 2], a            ; shot index
.loop:
    ld a, [wTmp + 2]
    cp MAX_SHOTS
    ret nc
    ld l, a                     ; HL = its record
    add a, a
    add a, l
    add a, a                    ; x6
    ld e, a
    ld d, 0
    ld hl, wShots
    add hl, de
    push hl
    call ShotTick
    pop hl
    ld a, [wTmp + 2]
    inc a
    ld [wTmp + 2], a
    jr .loop

; One shot, HL = its record.
ShotTick:
    ld d, h
    ld e, l
    ld bc, 4
    add hl, bc
    ld a, [hl]
    and a
    ret z                       ; not in use
    dec [hl]
    ret z                       ; gone this frame
    ld h, d
    ld l, e
    call ShotMove
    jr c, .kill
    ld a, [hl+]                 ; the fast ones step again every other frame
    inc hl
    inc hl
    inc hl
    inc hl
    bit SF_FAST, [hl]
    ld h, d
    ld l, e
    jr z, .moved
    ld a, [wFrame]
    and 1
    jr z, .moved
    call ShotMove
    jr c, .kill
.moved:
    ; the balloon
    call ShotBalloon
    jr c, .used
    ; the critters
    jp ShotCritters
.used:
    ld h, d
    ld l, e
    ld bc, 5
    add hl, bc
    bit SF_PIERCE, [hl]
    ret nz
.kill:
    ld h, d
    ld l, e
    ld bc, 4
    add hl, bc
    ld [hl], 0
    ret

; Move the shot at HL (= DE) one step. Carry set if it left the screen or hit
; an obstacle. Keeps HL, DE.
ShotMove:
    push hl
    ld a, [hl+]                 ; x
    ld b, a
    ld a, [hl+]                 ; y
    ld c, a
    ld a, [hl+]                 ; vx
    add a, b
    cp 160
    jr nc, .out
    ld b, a
    ld a, [hl]                  ; vy
    add a, c
    cp 128
    jr nc, .out
    ld c, a
    pop hl
    ld [hl], b
    inc hl
    ld [hl], c
    dec hl
    push hl
    push de
    call CellAt
    pop de
    pop hl
    cp 2
    ccf
    ret
.out:
    pop hl
    scf
    ret

; Carry set if the shot at DE popped the balloon.
ShotBalloon:
    ld a, [wBalState]
    cp BAL_FLY
    jr nz, .miss
    ld h, d
    ld l, e
    ld a, [wBalX]
    add a, 4
    ld b, a
    ld a, [hl+]
    call AbsDiff
    cp 7
    jr nc, .miss
    ld a, [wBalY]
    add a, 6
    ld b, a
    ld a, [hl]
    call AbsDiff
    cp 9
    jr nc, .miss
    ld a, BAL_POP
    ld [wBalState], a
    ld a, POP_LEN
    ld [wBalTimer], a
    push de
    ld hl, SfxPop
    call SfxPlay
    pop de
    scf
    ret
.miss:
    and a
    ret

; The shot at DE against each critter that is not calm yet.
ShotCritters:
    xor a
    ld [wTmp + 3], a            ; critter index
.loop:
    ld a, [wCritCount]
    ld b, a
    ld a, [wTmp + 3]
    cp b
    ret nc
    ; HL = its record
    ld c, a
    add a, a
    add a, a
    add a, c
    add a, a                    ; x10
    ld c, a
    ld b, 0
    ld hl, wCritters
    add hl, bc
    push hl
    ld bc, 8
    add hl, bc
    ld a, [hl]                  ; HP: 0 = calm
    pop hl
    and a
    jr z, .next
    ; went through it already?
    push hl
    ld h, d
    ld l, e
    ld bc, 5
    add hl, bc
    ld a, [wTmp + 3]
    inc a
    ld b, a
    ld a, [hl]
.bit:
    rrca
    dec b
    jr nz, .bit
    pop hl
    jr c, .next                 ; the bit for this critter was set
    ; close enough?
    push hl
    ld a, [hl+]
    add a, 8
    ld b, a
    ld a, [de]
    call AbsDiff
    call .near
    jr nc, .far
    ld a, [hl]
    add a, 8
    ld b, a
    inc de
    ld a, [de]
    dec de
    call AbsDiff
    call .near
    jr nc, .far
    pop hl
    call Shielded
    jr c, .blocked
    ; a hit
    push de
    push hl
    call ShotDamage
    pop hl
    ld b, a
    call HurtCritter
    pop de
    ld h, d
    ld l, e
    ld bc, 5
    add hl, bc
    bit SF_PIERCE, [hl]
    jr z, .gone
    ld a, [wTmp + 3]
    and a
    jr nz, .one
    set SF_HIT0, [hl]
    jr .next
.one:
    set SF_HIT1, [hl]
    jr .next
.gone:
    dec hl
    ld [hl], 0                  ; life 0: gone
    ret
.far:
    pop hl
.next:
    ld hl, wTmp + 3
    inc [hl]
    jp .loop
.near:                          ; carry if A is near enough for a hit
    ld b, a
    ld a, [wGiant]
    and a
    ld a, b
    jr z, .small
    cp GIANT_SHOT
    ret
.small:
    cp SHOT_HIT
    ret
.blocked:                       ; it bounces off: a tick, and the shot is gone
    ld a, $61
    ldh [rNR42], a
    ld a, $21
    ldh [rNR43], a
    ld a, $80
    ldh [rNR44], a
    ld h, d
    ld l, e
    ld bc, 4
    add hl, bc
    ld [hl], 0
    ret

; Carry set if the critter whose record is at HL shrugs off the shot at DE: a
; curled-up hedgehog, or a tortoise's shell from the front (not while it rests
; after a leap, nor from above or below). Keeps HL, DE.
Shielded:
    ld a, [wGiant]
    and a
    ret nz
    ld a, [wBiome]
    cp FOREST
    jr z, .hedgehog
    cp DESERT
    jr z, .tortoise
    and a
    ret
.hedgehog:
    push hl
    inc hl
    inc hl
    ld a, [hl+]                 ; state
    cp CR_REST
    jr nz, .no
    ld a, [hl+]                 ; timer
    cp CURL_OPEN
    jr c, .no
    ld a, [hl]                  ; dir: 1 after a leap
    and a
    jr z, .no
.yes:
    pop hl
    scf
    ret
.tortoise:
    push hl
    inc hl
    inc hl
    ld a, [hl]
    cp CR_WANDER
    jr z, .front
    cp CR_WARN
    jr nz, .no
.front:
    ld bc, 5
    add hl, bc
    ld c, [hl]                  ; facing: 0 right, 1 left
    ld h, d
    ld l, e
    inc hl
    inc hl
    ld a, [hl]                  ; the shot's x step
    and a
    jr z, .no
    rlca
    and 1                       ; 1: flying left, so it meets one facing right
    xor c
    jr nz, .yes
.no:
    pop hl
    and a
    ret

; B damage to the critter whose record (or the wCX copy) is at HL.
; At 0 it calms down: giggles, shows a heart, and gives stars.
HurtCritter:
    push hl
    ld de, 9
    add hl, de
    ld [hl], FLASH_LEN
    dec hl
    ld a, [hl]
    sub b
    jr z, .calm
    jr c, .calm
    ld [hl], a
    pop hl
    ld a, $A1                   ; a thump on the noise channel
    ldh [rNR42], a
    ld a, $55
    ldh [rNR43], a
    ld a, $80
    ldh [rNR44], a
    ret
.calm:
    ld [hl], 0
    pop hl
    ld a, [hl+]                 ; a burst of stars from its middle
    add a, 12
    ld [wBurstX], a
    ld a, [hl+]
    add a, 20
    ld [wBurstY], a
    ld a, BURST_LEN
    ld [wBurstT], a
    ld [hl], CR_HAPPY
    inc hl
    ld [hl], HAPPY_LEN
    ld a, [wWeapon]             ; and the weapon's own happy sound
    add a, a
    ld e, a
    ld d, 0
    ld hl, CalmSfx
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    call SfxPlay
    ld a, [wTier]
    ld e, a
    ld d, 0
    ld hl, StarsPerCalm
    add hl, de
    ld a, [hl]
    ld b, a
    ld a, [wGiant]
    and a
    ld a, b
    jr z, AddXP
    ld a, [wBiome]              ; a giant: a ribbon in the album, and more stars
    ld e, a
    ld hl, wRibbons
    add hl, de
    ld [hl], 1
    push bc
    call RibbonCount
    cp NUM_BIOMES
    ld hl, SfxTreasure
    jr nz, .sound
    ld hl, SfxAllNine           ; the ninth
.sound:
    call SfxPlay
    pop bc
    ld c, GIANT_STARS
    xor a
.stars:
    add a, b
    dec c
    jr nz, .stars
    ; fall through

; A more stars. Each level up gives a skill point (up to MAX_LEVEL).
AddXP:
    ld b, a
    ld a, [wLevel]
    cp MAX_LEVEL
    ret nc
    ld a, [wXP]
    add a, b
    ld [wXP], a
.check:
    ld a, [wLevel]
    ld e, a
    ld d, 0
    ld hl, LevelNeed
    add hl, de
    ld b, [hl]
    ld a, [wXP]
    cp b
    ret c
    sub b
    ld [wXP], a
    ld a, [wLevel]
    inc a
    ld [wLevel], a
    ld hl, wPoints
    inc [hl]
    ld a, LVL_FLASH
    ld [wLvlFlash], a
    ld a, 1
    ld [wHudDirty], a
    ld hl, SfxLevel
    call SfxPlay
    ld a, [wLevel]
    cp MAX_LEVEL
    jr c, .check
    xor a
    ld [wXP], a
    ret

; ---------------------------------------------------------------- the balloon

BalloonTick:
    ld a, [wBalState]
    cp BAL_FLY
    jr z, .fly
    cp BAL_POP
    jr z, .pop
    cp BAL_CAPSULE
    ret nz
    ; the gift on the ground: walk onto it
    ld a, [wBalX]
    ld b, a
    ld a, [wPlayerX]
    add a, 4
    call Near
    ret nc
    ld a, [wBalY]
    ld b, a
    ld a, [wPlayerY]
    call Near
    ret nc
    xor a
    ld [wBalState], a
    jp GiftStars
.fly:
    ld hl, wBalTimer
    ld a, [hl]
    and a
    jr z, .rise
    dec [hl]
    ret
.rise:
    ld [hl], BALLOON_RISE - 1
    ld hl, wBalY
    dec [hl]
    jr nz, .sway
    xor a                       ; floated away
    ld [wBalState], a
    ret
.sway:
    ld a, [wFrame]
    and 15
    ret nz
    ld a, [wFrame]
    and 16
    ld a, [wBalX]
    jr z, .left
    inc a
    jr .x
.left:
    dec a
.x:
    ld [wBalX], a
    ret
.pop:
    ld hl, wBalTimer
    dec [hl]
    ret nz
    ; the gift drops where the balloon was, onto open ground
    ld a, [wBalX]
    cp EDGE_RIGHT + 4
    jr c, .xok
    ld a, EDGE_RIGHT + 4
.xok:
    ld [wBalX], a
    add a, 4
    ld b, a
    ld a, [wBalY]
    cp EDGE_DOWN
    jr c, .yok
    ld a, EDGE_DOWN
.yok:
    ld [wBalY], a
    add a, 10
    ld c, a
    call CellAt
    cp 2
    jr c, .ground
    ld a, 3 * 16 + 2            ; row 3 is open, but at the ends of it
    ld [wBalY], a               ; a wall of the world maze may stand:
    ld c, 3 * 16 + 12           ; then the middle, which always is
    call CellAt
    cp 2
    jr c, .ground
    ld a, 4 * 16 + 4
    ld [wBalX], a
.ground:
    ld a, BAL_CAPSULE
    ld [wBalState], a
    ret

; The gift: a handful of stars, more on harder screens.
GiftStars:
    ld a, [wTier]
    ld e, a
    ld d, 0
    ld hl, GiftStarTable
    add hl, de
    ld a, [hl]
    call AddXP
    ld a, 1
    ld [wHudDirty], a
    ld hl, SfxPower
    jp SfxPlay

; ---------------------------------------------------------------- skills

; Once every critter on the screen is calm, remember the screen, so they are
; still friends when the bunny comes back (and give no stars a second time).
FriendTick:
    ld a, [wFriendDone]
    and a
    ret nz
    ld a, [wCritCount]
    and a
    ret z
    ld b, a
    ld hl, wCritters + 8        ; hit points of the first one
    ld de, CRIT_SIZE
.each:
    ld a, [hl]
    and a
    ret nz
    add hl, de
    dec b
    jr nz, .each
    ld a, 1
    ld [wFriendDone], a
    ld a, [wUnder]              ; a room below: one of them will visit the garden
    and a
    jr z, .list
    ld a, [wBiome]
    ld e, a
    ld hl, wGuests
    ld d, 0
    add hl, de
    set 0, [hl]
.list:
    call FriendList
    ld c, 8
    jp AddPair

; HL = the list of screens whose critters are friends: the rooms below
; burrows keep their own.
FriendList:
    ld hl, wFriendCount
    ld a, [wUnder]
    and a
    ret z
    ld hl, wDeepCount
    ret

; MEND: refill one bubble every MendTime[rank] x 4 frames, up to BUBBLE's rank.
MendTick:
    ld c, SK_BUBBLE
    call Rank
    ld b, a
    ld a, [wBubbles]
    cp b
    jr c, .low
    ld c, SK_MEND               ; full: keep the timer wound up
    call Rank
    ld e, a
    ld d, 0
    ld hl, MendTime
    add hl, de
    ld a, [hl]
    ld [wMendTimer], a
    ret
.low:
    ld a, [wFrame]
    and 3
    ret nz
    ld hl, wMendTimer
    dec [hl]
    ret nz
    ld hl, wBubbles
    inc [hl]
    ld a, 1
    ld [wHudDirty], a
    ld hl, SfxPick
    jp SfxPlay

; MAGNET: carrots and gifts close to the bunny drift toward it.
MagnetTick:
    ld c, SK_MAGNET
    call Rank
    and a
    ret z
    ld e, a
    ld d, 0
    ld hl, MagnetRange
    add hl, de
    ld a, [hl]
    ld [wTmp + 3], a
    ld a, [wCarrotHere]
    and a
    jr z, .drop
    ld hl, wCarrotX
    ld e, 0
    call .pull
.drop:
    ld a, [wDropHere]
    and a
    jr z, .letter
    ld hl, wDropX
    ld e, 0
    call .pull
.letter:
    ld a, [wBalState]
    cp BAL_CAPSULE
    ret nz
    ld hl, wBalX
    ld e, 4
    ; fall through
.pull:                          ; the thing at HL (x, y) toward the bunny + (E, 0)
    ld a, [wPlayerX]
    add a, e
    ld b, a
    ld a, [wPlayerY]
    ld c, a
    ld a, [wTmp + 3]
    ld d, a
    ld a, [hl+]
    call .far
    ret nc
    ld a, [hl]
    push bc
    ld b, c
    call .far
    pop bc
    ret nc
    ld a, [hl]                  ; y one step toward
    cp c
    jr z, .y
    jr c, .ydown
    dec [hl]
    jr .y
.ydown:
    inc [hl]
.y:
    dec hl
    ld a, [hl]
    cp b
    ret z
    jr c, .xright
    dec [hl]
    ret
.xright:
    inc [hl]
    ret
.far:                           ; carry set if |A - B| < D
    push bc
    call AbsDiff
    pop bc
    cp d
    ret

; ---------------------------------------------------------------- drawing

; Shots (objects 16-21), the balloon or its gift (22, with the pop puff at
; 12-13) and the level-up star over the bunny (23).
DrawCombat:
    ld a, [wWeapon]             ; each weapon's own shot picture
    ld e, a
    ld d, 0
    ld hl, ShotTiles
    add hl, de
    ld a, [hl]
    ld [wTmp + 4], a
    ld hl, ShotAttrs
    add hl, de
    ld a, [hl]
    ld [wTmp + 5], a
    ld hl, ShadowOAM + 16 * 4
    ld de, wShots
    ld b, MAX_SHOTS
.shot:
    push bc
    push de
    ld a, e
    add a, 4
    ld e, a
    ld a, d
    adc a, 0
    ld d, a
    ld a, [de]                  ; life
    pop de
    and a
    jr z, .hide
    ld a, [de]                  ; x
    inc de
    add a, 8 - 4
    ld b, a
    ld a, [de]                  ; y
    dec de
    add a, 16 - 4
    ld [hl+], a
    ld a, b
    ld [hl+], a
    ld a, [wTmp + 4]
    ld [hl+], a
    ld a, [wTmp + 5]
    ld [hl+], a
    jr .nextshot
.hide:
    xor a
    ld [hl+], a
    inc hl
    inc hl
    inc hl
.nextshot:
    ld a, e
    add a, SHOT_SIZE
    ld e, a
    ld a, d
    adc a, 0
    ld d, a
    pop bc
    dec b
    jr nz, .shot
    ; the balloon (object 22) and the pop puff (12-13)
    ld hl, ShadowOAM + 48
    call HideTwo
    ld hl, ShadowOAM + 22 * 4
    ld a, [wBalState]
    cp BAL_FLY
    jr z, .balloon
    cp BAL_CAPSULE
    jr z, .capsule
    cp BAL_POP
    jr nz, .noballoon
    ld a, [wBalY]
    add a, 16
    ld c, a
    ld a, [wBalX]
    add a, 8 - 4
    ld b, a
    ld d, SPR_PUFF
    ld e, $14
    ld hl, ShadowOAM + 48
    call TwoObjects
    ld hl, ShadowOAM + 22 * 4
.noballoon:
    xor a
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    jr .star
.balloon:
    ld d, SPR_BALLOON
    jr .gift
.capsule:
    ld d, SPR_CAPSULE
.gift:
    ld a, [wBalY]
    add a, 16
    ld [hl+], a
    ld a, [wBalX]
    add a, 8
    ld [hl+], a
    ld a, d
    ld [hl+], a
    ld a, $13
    ld [hl+], a
.star:
    ; level up: a star over the bunny (object 23)
    ld a, [wLvlFlash]
    and a
    jr z, .nostar
    srl a
    srl a
    srl a
    ld b, a                     ; rises as it fades
    ld a, [wPlayerY]
    add a, b
    sub 8
    jr c, .top
    cp 16
    jr nc, .sy
.top:
    ld a, 16
.sy:
    ld [hl+], a
    ld a, [wPlayerX]
    add a, 8 + 4
    ld [hl+], a
    ld a, SPR_STAR
    ld [hl+], a
    ld a, $13
    ld [hl], a
    ret
.nostar:
    xor a
    ld [hl], a
    ret

; Hide objects 16-23 (Cuddle mode and the map).
HideCombat:
    ld hl, ShadowOAM + 16 * 4
    ld b, 8
    xor a
.loop:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .loop
    ret

; Directions 0-15 (clockwise from right): x and y steps of about 3 pixels.
ShotVel:
    db 3, 0,  3, 1,  2, 2,  1, 3,  0, 3,  $FF, 3,  $FE, 2,  $FD, 1
    db $FD, 0,  $FD, $FF,  $FE, $FE,  $FF, $FD,  0, $FD,  1, $FD,  2, $FE,  3, $FF

; The d-pad (right, left, up, down bits) -> aim 0-7, or $FF.
AimTable:
    db $FF, 0, 4, $FF, 6, 7, 5, $FF, 2, 1, 3, $FF, $FF, $FF, $FF, $FF


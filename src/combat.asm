; combat.asm - Adventure mode's shots, weapons and growth.
;
; B (held) fires the current weapon the way the bunny last walked (8 ways).
; Shots calm critters down: each has a few hit points by the screen's tier,
; and at 0 it giggles and becomes a friend for the rest of the visit, which
; gives stars. Stars make levels, and each level gives a skill point for the
; tree (tree.asm). Some screens have a balloon with a letter; popping it
; drops the letter, and picking that up changes the weapon or raises its
; level (Contra style). Every number lives in tools/balance.py.
; Nothing here runs in Cuddle mode.

DEF SHOT_SIZE   EQU 6           ; x, y (centre), vx, vy, life, flags
DEF SF_HIT0     EQU 0           ; flags: already went through critter 0 / 1
DEF SF_HIT1     EQU 1
DEF SF_PIERCE   EQU 2
DEF SF_FAST     EQU 3
DEF SF_HOMING   EQU 4

DEF BAL_NONE    EQU 0
DEF BAL_FLY     EQU 1
DEF BAL_POP     EQU 2
DEF BAL_CAPSULE EQU 3
DEF POP_LEN     EQU 12
DEF FLASH_LEN   EQU 8
DEF LVL_FLASH   EQU 90

DEF SK_BIG      EQU 0
DEF SK_QUICK    EQU 1
DEF SK_PIERCE   EQU 2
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
    ld bc, wSaveEnd - wLevel
    xor a
    call MemFill
    ld a, 1
    ld [wLevel], a
    xor a
    ld [wBubbles], a
    ret

; On entering a screen (both modes): no shots, the tier, the balloon.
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
    ; the tier: the larger distance from screen (0, 0), around the wrap
    ld a, [wRegionX]
    call .dist
    ld b, a
    ld a, [wRegionY]
    call .dist
    cp b
    jr nc, .far
    ld a, b
.far:
    ld b, 0
.div:
    cp TIER_STEP
    jr c, .divided
    sub TIER_STEP
    inc b
    jr .div
.divided:
    ld a, b
    cp NUM_TIERS
    jr c, .tier
    ld a, NUM_TIERS - 1
.tier:
    ld [wTier], a
    ; a balloon, only in Adventure and while the carrot is still here
    ld a, [wMode]
    and a
    ret z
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
.dist:                          ; |A| as a signed screen number
    bit 7, a
    ret z
    cpl
    inc a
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

; DE = rank(skill C) * 16 + weapon * 4 + that weapon's level: an index into
; the tables build.py makes from tools/balance.py.
WeaponIndex:
    call Rank
    swap a
    ld b, a
    ld a, [wWeapon]
    ld e, a
    ld d, 0
    ld hl, wWeapLv
    add hl, de
    ld a, e
    add a, a
    add a, a
    add a, b
    add a, [hl]
    ld e, a
    ld d, 0
    ret

; A = the damage one shot does now.
ShotDamage:
    ld c, SK_BIG
    call WeaponIndex
    ld hl, DamageTable
    add hl, de
    ld a, [hl]
    ret

; A = the weapon level of the current weapon (0 for the seed shooter).
WeaponLevel:
    ld a, [wWeapon]
    ld e, a
    ld d, 0
    ld hl, wWeapLv
    add hl, de
    ld a, [hl]
    ret

; One volley of the current weapon.
FireVolley:
    ld c, SK_QUICK
    call WeaponIndex
    ld hl, FireCdTable
    add hl, de
    ld a, [hl]
    ld [wFireCD], a
    ; flags and life
    ld c, SK_PIERCE
    call Rank
    ld b, a                     ; B = pierce rank
    ld c, 0                     ; C = flags
    and a
    jr z, .nopierce
    set SF_PIERCE, c
.nopierce:
    ld a, b                     ; life = SHOT_LIFE + PIERCE_LIFE * rank
    ld d, SHOT_LIFE
    and a
    jr z, .lifed
.lifeadd:
    ld a, d
    add a, PIERCE_LIFE
    ld d, a
    dec b
    jr nz, .lifeadd
.lifed:
    push de
    call WeaponLevel
    pop de
    ld b, a                     ; B = weapon level
    ld a, [wWeapon]
    cp 2
    jr nz, .notrapid
    ld a, b
    cp 2
    jr c, .flagsdone
    set SF_FAST, c
    cp 3
    jr c, .flagsdone
    set SF_PIERCE, c
    jr .flagsdone
.notrapid:
    cp 3
    jr nz, .flagsdone
    set SF_HOMING, c
    ld a, d
    add a, HOMING_LIFE
    ld d, a
.flagsdone:
    ld a, d
    ld [wTmp], a                ; life
    ld a, c
    ld [wTmp + 1], a            ; flags
    ; the directions: VolleyTable[weapon * 4 + level] points at offsets ending in $80
    ld a, [wWeapon]
    add a, a
    add a, a
    add a, b
    add a, a
    ld e, a
    ld d, 0
    ld hl, VolleyTable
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
    ; homing: steer toward the first critter that is not calm yet
    ld bc, 5
    add hl, bc
    bit SF_HOMING, [hl]
    ld h, d
    ld l, e
    call nz, ShotSteer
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

; Turn the homing shot at HL (= DE) a little toward its target.
ShotSteer:
    ld a, [wFrame]
    and 3
    ret nz
    ld a, [wCritCount]
    ld b, a
    ld hl, wCritters
.find:
    push hl
    ld a, l
    add a, 8
    ld l, a
    ld a, h
    adc a, 0
    ld h, a
    ld a, [hl]                  ; HP
    pop hl
    and a
    jr nz, .found
    ld a, l
    add a, CRIT_SIZE
    ld l, a
    ld a, h
    adc a, 0
    ld h, a
    dec b
    jr nz, .find
    ld h, d
    ld l, e
    ret
.found:
    ld a, [hl+]                 ; target centre
    add a, 8
    ld b, a
    ld a, [hl]
    add a, 8
    ld c, a
    ld h, d
    ld l, e
    ld a, [hl+]                 ; x
    inc hl
    push hl                     ; HL = vx
    call .turn
    pop hl
    ld h, d
    ld l, e
    inc hl
    ld a, [hl+]                 ; y
    inc hl
    ld b, c
    call .turn
    ld h, d
    ld l, e
    ret
.turn:                          ; nudge the speed at HL toward B from A, -3..3
    cp b
    ld a, [hl]
    jr z, .done
    jr nc, .less
    cp 3
    ret z
    inc a
    jr .store
.less:
    cp $FD
    ret z
    dec a
.store:
    ld [hl], a
.done:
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
    cp SHOT_HIT
    jr nc, .far
    ld a, [hl]
    add a, 8
    ld b, a
    inc de
    ld a, [de]
    dec de
    call AbsDiff
    cp SHOT_HIT
    jr nc, .far
    pop hl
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
    jr .loop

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
    inc hl
    inc hl
    ld [hl], CR_HAPPY
    inc hl
    ld [hl], HAPPY_LEN
    ld hl, SfxGiggle
    call SfxPlay
    ld a, [wTier]
    ld e, a
    ld d, 0
    ld hl, StarsPerCalm
    add hl, de
    ld a, [hl]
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
    ; the letter on the ground: walk onto it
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
    ld a, [wBalType]
    jp GainWeapon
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
    ; the letter drops where the balloon was, onto open ground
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
    ld a, 3 * 16 + 2            ; row 3 is always open
    ld [wBalY], a
.ground:
    ld a, BAL_CAPSULE
    ld [wBalState], a
    ret

; Pick up weapon A: the same one goes up a level (to 3), another one is
; switched to, keeping the level it had (at least 1).
GainWeapon:
    ld b, a
    ld e, a
    ld d, 0
    ld hl, wWeapLv
    add hl, de
    ld a, [wWeapon]
    cp b
    jr nz, .switch
    ld a, [hl]
    cp MAX_RANK
    jr nc, .done
    inc [hl]
    jr .done
.switch:
    ld a, b
    ld [wWeapon], a
    ld a, [hl]
    and a
    jr nz, .done
    inc [hl]
.done:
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
    ld hl, wFriendCount
    ld c, 8
    jp AddPair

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

; MAGNET: carrots and letters close to the bunny drift toward it.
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

; Shots (objects 16-21), the balloon or its letter (22, with the pop puff at
; 12-13) and the level-up star over the bunny (23).
DrawCombat:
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
    ld a, SPR_SHOT
    ld [hl+], a
    ld a, $14                   ; soap bubbles, in the puff's palette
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
    jr .letter
.capsule:
    ld d, SPR_CAPSULE
.letter:
    ld a, [wBalType]
    dec a
    add a, a
    add a, d
    ld d, a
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

; Each weapon's directions, as offsets from the aim in sixteenths.
VolleyTable:
    dw VolOne, VolOne, VolOne, VolOne               ; seed
    dw VolThree, VolThree, VolFive, VolFive         ; spread
    dw VolOne, VolOne, VolOne, VolOne               ; rapid
    dw VolOne, VolOne, VolTwo, VolThree             ; homing
VolOne:
    db 0, $80
VolTwo:
    db $FF, 1, $80
VolThree:
    db $FF, 0, 1, $80
VolFive:
    db $FE, $FF, 0, 1, 2, $80

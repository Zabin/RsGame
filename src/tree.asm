; tree.asm - Adventure mode's skill tree (Start). Three branches of three
; skills, like a Diablo 2 tab. WEAPON holds three ways to shoot, open from
; the start: A on one learns it and puts it in use; A on a learnt one that
; isn't in use switches to it for free. In GUARD and SPEED the middle row
; opens at level TIER2_LEVEL and the bottom row at TIER3_LEVEL, each after
; one point in the skill above it.
; Every level gives one point; a skill takes up to MAX_RANK of them, so the
; tree can't all be filled and the player chooses a way to grow.
; D-pad moves, A learns, B / Start / Select goes back.

DEF TREE_ROW0   EQU 5           ; the name rows are 5, 8 and 11; pips under them

; A = the state of skill C: 0 can learn, 1 mastered, 2 needs level 3 and the
; one above, 3 needs level 6 and the one above, 4 no points, 5 a weapon that
; is learnt but not in use. Keeps C.
SkillState:
    call SkillLocked
    ret nz
    ld b, 0
    ld hl, wRanks
    add hl, bc
    ld a, c                     ; a learnt weapon not in use: A switches to it
    cp 3
    jr nc, .rank
    ld a, [hl]
    and a
    jr z, .rank
    ld a, [wWeapon]
    dec a
    cp c
    ld a, 5
    ret nz
.rank:
    ld a, [hl]
    cp MAX_RANK
    ld a, 1
    ret nc
    ld a, [wPoints]
    and a
    ld a, 4
    ret z
    xor a
    ret

; NZ (and A = 2 or 3) if skill C is still locked. Keeps C.
SkillLocked:
    ld a, c                     ; the WEAPON branch is always open
    cp 3
    jr nc, .branch
    xor a
    ret
.branch:
    ld a, c                     ; tier = C mod 3
    ld b, 0
.mod:
    cp 3
    jr c, .tier
    sub 3
    inc b
    jr .mod
.tier:
    and a
    ret z                       ; the top row is always open
    ld d, a                     ; D = tier
    ld e, TIER2_LEVEL
    cp 1
    jr z, .lv
    ld e, TIER3_LEVEL
.lv:
    ld a, [wLevel]
    cp e
    jr c, .locked
    push bc                     ; one point in the skill above?
    ld b, 0
    dec c
    ld hl, wRanks
    add hl, bc
    pop bc
    ld a, [hl]
    and a
    jr z, .locked
    xor a
    ret
.locked:
    ld a, d
    inc a                       ; 2 or 3
    ret

; For the text: state A of skill C becomes 6 ("in use") for the weapon in
; use when there is nothing to learn on it.
InUse:
    cp 1
    jr z, .maybe
    cp 4
    ret nz
.maybe:
    ld b, a
    ld a, c
    inc a
    ld e, a
    ld a, [wWeapon]
    cp e
    ld a, b
    ret nz
    ld a, 6
    ret

TreeEnter:
    call LcdOff
    ld a, STATE_TREE
    ld [wGameState], a
    xor a
    ld [wHop], a
    ld [wSCX], a
    ld [wSCY], a
    ldh [rSCX], a
    ldh [rSCY], a
    ld [wOrgRow], a             ; the screen comes back at the map's top-left
    ld [wOrgCol], a
    ld [wTreeDirty], a
    ld hl, ShadowOAM + 8        ; only the cursor
    ld b, 38
.hide:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .hide
    ld [ShadowOAM], a
    ld [ShadowOAM + 4], a
    call TreeDraw
    call TreeCursor
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    ret

; The whole tree screen (LCD off).
TreeDraw:
    ld hl, MAP0
    ld bc, 16 * 32
    xor a
    call MemFill
    ld a, [wIsCGB]
    cp $11
    jr nz, .text
    ld a, 1
    ldh [rVBK], a
    ld hl, MAP0
    ld bc, 16 * 32
    xor a
    call MemFill
    xor a
    ldh [rVBK], a
    ld a, $80 | 8               ; BG palettes 1-4: locked, power, guard, speed
    ldh [rBCPS], a
    ld hl, TreePals
    ld b, 32
.pal:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .pal
.text:
    ld hl, MAP0 + 1
    ld de, TxtLevel
    call PrintText
    ld a, [wLevel]
    call ToBCD
    ld hl, MAP0 + 7
    call PrintBCD
    ld hl, MAP0 + 11
    ld de, TxtPoints
    call PrintText
    ld a, [wPoints]
    call ToBCD
    ld hl, MAP0 + 18
    call PrintBCD
    ld hl, MAP0 + 32 + 1
    ld de, TxtStars
    call PrintText
    ld a, [wLevel]
    cp MAX_LEVEL
    jr c, .stars
    ld hl, MAP0 + 32 + 7
    ld de, TxtMax
    call PrintText
    jr .branches
.stars:
    ld a, [wXP]
    ld hl, MAP0 + 32 + 7
    call PrintDec3
    ld hl, MAP0 + 32 + 11
    ld de, TxtOf
    call PrintText
    ld a, [wLevel]
    ld e, a
    ld d, 0
    ld hl, LevelNeed
    add hl, de
    ld a, [hl]
    ld hl, MAP0 + 32 + 14
    call PrintDec3
.branches:
    ld c, 0                     ; C = branch
.branch:
    ld a, c
    add a, a
    add a, a
    add a, a
    sub c                       ; x7
    ld l, a
    ld h, 0
    ld de, MAP0 + 3 * 32
    add hl, de
    push bc
    push hl
    ld a, c                     ; the branch's name, 6 tiles each
    add a, a
    add a, c
    add a, a
    ld e, a
    ld d, 0
    ld hl, BranchNames
    add hl, de
    ld d, h
    ld e, l
    pop hl
    push hl
    ld b, 6
    call PrintFixed
    pop hl
    pop bc
    ld a, c
    add a, 2                    ; palette 2-4
    ld b, 6
    call AttrRun
    inc c
    ld a, c
    cp 3
    jr nz, .branch
    ; the nine skills
    ld c, 0
.skill:
    call PadReleases
    push bc
    call SkillCell              ; HL = the name's tile
    push hl
    ld a, c                     ; name: 6 tiles each
    add a, a
    add a, c
    add a, a
    ld e, a
    ld d, 0
    ld hl, SkillNames
    add hl, de
    ld d, h
    ld e, l
    pop hl
    push hl
    ld b, 6
    call PrintFixed
    ld a, c                     ; a mark after the weapon in use
    cp 3
    jr nc, .nomark
    inc a
    ld b, a
    ld a, [wWeapon]
    cp b
    jr nz, .nomark
    dec hl                      ; right after the name
    ld [hl], MARK_TILE
.nomark:
    pop hl
    push hl
    ld de, 32                   ; under it: the skill's picture
    add hl, de
    ld a, c
    add a, SKILL_ICONS
    ld [hl+], a
    inc hl
    push hl                     ; still locked: "LV3" or "LV6" in place of pips
    call SkillLocked
    pop hl
    jr z, .open
    ld b, a                     ; A = 2 or 3: DE = LockText + (A - 2) * 3
    add a, a
    add a, b
    ld de, LockText - 6
    add a, e
    ld e, a
    jr nc, .lt
    inc d
.lt:
    ld b, 3
    call PrintFixed
    jr .pipsdone
.open:
    ld b, 0
    ld de, wRanks
    ld a, e
    add a, c
    ld e, a
    ld a, d
    adc a, 0
    ld d, a
    ld a, [de]
    ld b, a
    ld d, 3
.pip:
    ld a, PIP_EMPTY
    dec b
    bit 7, b
    jr nz, .put
    ld a, PIP_FULL
.put:
    ld [hl+], a
    dec d
    jr nz, .pip
.pipsdone:
    pop hl
    pop bc
    push bc
    push hl
    call SkillLocked            ; palette: grey while locked
    ld a, 1
    jr nz, .grey
    ld a, c                     ; else the branch's: C / 3 + 2
    ld b, 2
.div:
    cp 3
    jr c, .pal2
    sub 3
    inc b
    jr .div
.pal2:
    ld a, b
.grey:
    pop hl
    push af
    ld b, 6
    call AttrRun
    pop af
    ld de, 32
    add hl, de
    ld b, 6
    call AttrRun
    pop bc
    inc c
    ld a, c
    cp 9
    jp nz, .skill
    ; fall through

; The cursor skill's effect, next rank and state on rows 13-15 (safe in VBlank).
TreeText:
    ld a, [wTreeCur]
    ld c, a
    ld l, a                     ; x20
    ld h, 0
    add hl, hl
    add hl, hl
    ld d, h
    ld e, l
    add hl, hl
    add hl, hl
    add hl, de
    ld de, SkillEffects
    add hl, de
    ld d, h
    ld e, l
    ld hl, MAP0 + 13 * 32
    ld b, 20
    call PrintFixed
    ld a, [wTreeCur]            ; what the next rank gives: RankTexts[skill * 4 + rank]
    ld c, a
    ld b, 0
    ld hl, wRanks
    add hl, bc
    ld a, c
    add a, a
    add a, a
    add a, [hl]
    ld l, a                     ; x20
    ld h, 0
    add hl, hl
    add hl, hl
    ld d, h
    ld e, l
    add hl, hl
    add hl, hl
    add hl, de
    ld de, RankTexts
    add hl, de
    ld d, h
    ld e, l
    ld hl, MAP0 + 14 * 32
    ld b, 20
    call PrintFixed
    ld a, [wTreeCur]
    ld c, a
    call SkillState
    call InUse
    ld l, a                     ; x20
    ld h, 0
    add hl, hl
    add hl, hl
    ld d, h
    ld e, l
    add hl, hl
    add hl, hl
    add hl, de
    ld de, StateTexts
    add hl, de
    ld d, h
    ld e, l
    ld hl, MAP0 + 15 * 32
    ld b, 20
    ; fall through

; Copy B tiles from DE to HL.
PrintFixed:
    ld a, [de]
    ld [hl+], a
    inc de
    dec b
    jr nz, PrintFixed
    ret

; Colour B tiles from HL with palette A (Game Boy Color only; LCD off). Keeps HL, C.
AttrRun:
    ld e, a
    ld a, [wIsCGB]
    cp $11
    ret nz
    push hl
    ld a, 1
    ldh [rVBK], a
.loop:
    ld a, e
    ld [hl+], a
    dec b
    jr nz, .loop
    xor a
    ldh [rVBK], a
    pop hl
    ret

; HL = the name tile of skill C: row 5 + tier * 3, column branch * 7. Keeps C.
SkillCell:
    ld a, c
    ld b, 0                     ; B = branch
.mod:
    cp 3
    jr c, .tier
    sub 3
    inc b
    jr .mod
.tier:
    ld e, a                     ; row = 5 + 3 * tier
    add a, a
    add a, e
    add a, TREE_ROW0
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    add hl, hl
    ld a, b
    add a, a
    add a, a
    add a, a
    sub b
    ld e, a
    ld d, 0
    add hl, de
    ld de, MAP0
    add hl, de
    ret

; A (0-99) -> two BCD digits in A.
ToBCD:
    ld b, 0
.tens:
    cp 10
    jr c, .done
    sub 10
    inc b
    jr .tens
.done:
    swap b
    or b
    ret

; Two digits of the BCD number A at HL.
PrintBCD:
    ld b, a
    swap a
    and $0F
    inc a
    ld [hl+], a
    ld a, b
    and $0F
    inc a
    ld [hl], a
    ret

; The arrow over the chosen skill's name (object 14).
TreeCursor:
    ld a, [wTreeCur]
    ld b, 0
.mod:
    cp 3
    jr c, .tier
    sub 3
    inc b
    jr .mod
.tier:
    ld c, a
    add a, a
    add a, c
    add a, TREE_ROW0            ; name row
    add a, a
    add a, a
    add a, a                    ; x8 pixels
    add a, 16 - 11
    ld [ShadowOAM + 56], a
    ld a, b
    add a, a
    add a, a
    add a, a
    sub b
    add a, a
    add a, a
    add a, a                    ; column x8
    add a, 8 + 4
    ld [ShadowOAM + 57], a
    ld a, SPR_ARROW
    ld [ShadowOAM + 58], a
    ld a, $13
    ld [ShadowOAM + 59], a
    ret

TreeUpdate:
    ld a, [wJoyPressed]
    ld b, a
    and PAD_B | PAD_START | PAD_SELECT
    jp nz, .back
    ld a, [wTreeCur]
    ld c, a
    bit 4, b                    ; right: the next branch
    jr z, .notright
    cp 6
    jr nc, .notright
    add a, 3
    jr .moved
.notright:
    bit 5, b                    ; left
    jr z, .notleft
    cp 3
    jr c, .notleft
    sub 3
    jr .moved
.notleft:
    bit 7, b                    ; down: the next tier
    jr z, .notdown
    call .tierof
    cp 2
    jr z, .notdown
    ld a, c
    inc a
    jr .moved
.notdown:
    bit 6, b                    ; up
    jr z, .notup
    call .tierof
    and a
    jr z, .notup
    ld a, c
    dec a
    jr .moved
.notup:
    bit 0, b                    ; A: learn
    jp z, TreeCursor
    call SkillState
    cp 5
    jr z, .use
    and a
    jr nz, .cant
    ld b, 0
    ld hl, wRanks
    add hl, bc
    inc [hl]
    ld hl, wPoints
    dec [hl]
    ld a, c
    cp SK_BUBBLE
    jr nz, .weapon
    ld hl, wBubbles
    inc [hl]
.weapon:
    ld a, c                     ; a weapon just learnt is put in use
    cp 3
    jr nc, .learnt
.use:
    ld a, c
    inc a
    ld [wWeapon], a
.learnt:
    ld a, 1
    ld [wHudDirty], a
    ld hl, SfxPower
    call SfxPlay
    ld a, 1                     ; redrawn first thing in the next VBlank, so
    ld [wTreeRedraw], a         ; the screen is off as briefly as can be
    jp TreeCursor
.cant:
    ld hl, SfxWarn
    jp SfxPlay
.moved:
    ld [wTreeCur], a
    ld a, 1
    ld [wTreeDirty], a
    ld hl, SfxPick
    call SfxPlay
    jp TreeCursor
.tierof:
    ld a, c
.m3:
    cp 3
    ret c
    sub 3
    jr .m3
.back:
    xor a
    ld [ShadowOAM + 56], a
    call LcdOff
    ld a, STATE_PLAY
    ld [wGameState], a
    call LoadBiomePalettes
    call DrawRegion
    call UpdateSprites
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    jp SaveGame

; A as three digits at HL (LCD off, or in VBlank): the stars a level takes go up to 255.
PrintDec3:
    ld b, 1                     ; the digit 0's tile
.hundreds:
    cp 100
    jr c, .done
    sub 100
    inc b
    jr .hundreds
.done:
    ld [hl], b
    inc hl
    push hl
    call ToBCD
    pop hl
    jp PrintBCD

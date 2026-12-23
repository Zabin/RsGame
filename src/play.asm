; play.asm - walking about: the bunny, hopping, screens and carrots.

DEF HOP_LEN    EQU 16
DEF EDGE_RIGHT EQU 144          ; furthest the bunny's left edge goes (160 - 16)
DEF EDGE_DOWN  EQU 112          ; (128 - 16)

PlayEnter:
    call StorePicked
    call BuildGrounds
    ld a, STATE_PLAY
    ld [wGameState], a
    xor a
    ld [wUnder], a              ; a game always starts above ground
    ld [ShadowOAM + 56], a      ; the title's arrow
    ; fall through

; Build, draw and save the screen at wRegionX/Y. Music changes with the biome.
EnterRegion:
    call GenRegion
    ld a, [wIsHome]             ; the visitors' turns: once an entry (a screen may be
    and a                       ; built twice on the way in)
    jr z, .turns
    ld a, [wGuestAfter]
    ld [wGuestNext], a
.turns:
    ld a, [wPlayerX]            ; standing in a wall (a save from before the
    ld b, a                     ; world maze): step into the middle, always open
    ld a, [wPlayerY]
    ld c, a
    call Blocked
    jr nc, .clear
    ld a, 72
    ld [wPlayerX], a
    ld a, 50
    ld [wPlayerY], a
.clear:
    call StartCritters
    call PartyCheck
    call FringeNeeds
    ld a, [wUnder]              ; below: walls all round, no borders to show
    and a
    jr z, .borders
    xor a
    ld [wNeedA], a
    ld [wNeedB], a
.borders:
    call MakeDrawCells
    ld a, [wBiome]
    ld b, a
    ld a, [wMusBiome]
    cp b
    ld a, b
    call nz, StartMelody
    call LcdOff
    xor a                       ; the screen at the top-left of the map
    ld [wOrgRow], a
    ld [wOrgCol], a
    ld [wScrollDir], a
    ld [wSCX], a
    ld [wSCY], a
    ldh [rSCX], a
    ldh [rSCY], a
    call LoadBiomePalettes
    call LoadBiomeTiles
    call LoadFringes
    call DrawRegion
    call DrawHud
    call UpdateSprites
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    jp SaveGame

PlayUpdate:
    ld a, [wScrollDir]
    and a
    jp nz, ScrollTick           ; on the way to the next screen
    call ClockTick
    ld a, [wMode]
    and a
    jr nz, .quick
    ; Cuddle: only Select, held by itself, opens the map (little hands press
    ; everything), and it has to be let go before it can open it again
    ld hl, wStartHold
    ld a, [wJoyHeld]
    and PAD_SELECT
    jr z, .letgo
    ld a, [hl]
    inc a
    jr z, .notree
    ld a, [wJoyHeld]
    cp PAD_SELECT
    jr nz, .letgo
    inc [hl]
    ld a, [hl]
    cp MAP_HOLD
    jp z, MapEnter
    jr .notree
.letgo:
    ld [hl], 0
    jr .notree
.quick:
    ld a, [wJoyPressed]
    and PAD_SELECT
    jp nz, MapEnter
    ld a, [wJoyPressed]         ; Adventure: Start opens the skill tree
    and PAD_START
    jp nz, TreeEnter
.notree:
    ld a, [wMode]               ; Adventure: blink "+N" while points wait
    and a
    jr z, .noblink
    ld a, [wFrame]
    and 31
    jr nz, .noblink
    ld a, [wPoints]
    ld hl, wPointsShown
    or [hl]
    jr z, .noblink
    ld a, 1
    ld [wHudDirty], a
.noblink:
    ld a, [wKnock]
    and a
    jr z, .control
    call KnockTick              ; bumped: no walking until it is over
    call HopTick
    jr .after
.control:
    ld a, [wMode]
    and a
    jr z, .cuddle
    ld a, [wJoyPressed]         ; Adventure: A hops, B (held) fires
    and PAD_A
    jr z, .hopkey
    call AtBurrow               ; A on a burrow (or the way up): through it
    jp c, GoThrough
    or 1
    jr .hopkey
.cuddle:
    ld a, [wJoyPressed]         ; Cuddle: A or B hops
    and PAD_A | PAD_B
.hopkey:
    call nz, StartHop
    call HopTick
    xor a
    ld [wMoving], a
    call MoveX
    ret c                       ; went to another screen
    call MoveY
    ret c
    ; ZOOM: an extra pixel on some frames
    ld c, SK_ZOOM
    call Rank
    ld e, a
    ld d, 0
    ld hl, ZoomBits
    add hl, de
    ld b, [hl]
    ld a, [wFrame]
    and 3
    inc a
.zbit:
    rrc b
    dec a
    jr nz, .zbit
    jr nc, .nozoom
    call MoveX
    ret c
    call MoveY
    ret c
.nozoom:
    ld a, [wMoving]
    and a
    jr z, .after
    ld hl, wAnim
    inc [hl]
.after:
    call BlinkTick
    ld a, [wMode]
    and a
    call nz, CombatTick
    call CheckCarrot
    call CheckDrop
    call TrailTick
    call ThinkCritters
    call PartyTick
    call GiftTick
    jp UpdateSprites

; Carry set if the bunny stands on a burrow (or, below, the way up), on the ground.
AtBurrow:
    ld a, [wBurrowHere]
    and a
    ret z
    ld a, [wHop]
    and a
    ret nz
    ld a, [wBurrowX]
    ld b, a
    ld a, [wPlayerX]
    call Near
    ret nc
    ld a, [wBurrowY]
    ld b, a
    ld a, [wPlayerY]
    jp Near

; Down the burrow into the room below, or back up out of it onto the burrow.
GoThrough:
    ld a, [wUnder]
    xor 1
    ld [wUnder], a
    ld hl, SfxUp
    jr z, .built
    ld a, [wBurrowX]            ; remember where the burrow is: a save made
    ld [wUpX], a                ; below puts the bunny back on it
    ld a, [wBurrowY]
    ld [wUpY], a
    ld hl, SfxDown
.built:
    push hl
    call GenRegion              ; where the other end is
    ld a, [wBurrowX]
    ld [wPlayerX], a
    ld a, [wBurrowY]
    ld [wPlayerY], a
    xor a
    ld [wHop], a
    call EnterRegion
    pop hl
    call SfxPlay
    scf
    ret

StartHop:
    ld a, [wHop]
    and a
    ret nz
    ld a, HOP_LEN
    ld [wHop], a
    ld hl, SfxHop
    jp SfxPlay

BlinkTick:
    ld a, [wBlink]
    and a
    ret z
    dec a
    ld [wBlink], a
    ret

; One frame of being knocked back.
KnockTick:
    ld a, [wKnockSX]
    ld d, a
    ld e, 0
    ld hl, wPlayerX
    call StepAt
    ld a, [wKnockSY]
    ld e, a
    ld d, 0
    ld hl, wPlayerX
    call StepAt
    ld hl, wKnock
    dec [hl]
    ret

HopTick:
    ld a, [wHop]
    and a
    ret z
    ld c, SK_HOP                ; BIG HOP: the hop ticks more slowly
    call Rank
    and a
    jr z, .tick
    ld e, a
    ld d, 0
    ld hl, HopRate
    add hl, de
    ld a, [wHopSub]
    add a, [hl]
    ld [wHopSub], a
    ret nc
.tick:
    ld hl, wHop
    dec [hl]
    ret nz
    ; landed. In Cuddle flowers, shells and the like sing
    ld a, [wGameState]
    cp STATE_PLAY
    ret nz
    ld a, [wMode]
    and a
    ret nz
    ld a, [wPlayerX]
    add a, 8
    ld b, a
    ld a, [wPlayerY]
    add a, 12
    ld c, a
    call CellAt                 ; E = the block under the bunny
    ld d, 0
    ld hl, wDrawCells
    add hl, de
    ld a, [hl]
    cp 1
    jr z, SingNote
    cp GARDEN_SPROUT
    ret c
    ; fall through

; The next note of this biome's tune (rests are skipped) as a sound effect.
SingNote:
    ld hl, wSingPos
    ld a, [hl]
    inc a
    and 31
    ld [hl], a
    ld e, a
    ld d, 0
    ld hl, wMelody
    add hl, de
    ld a, [hl]
    cp $FF
    jr z, SingNote
    call NoteRegs
    ld hl, wSingSfx
    ld a, 16                    ; frames
    ld [hl+], a
    xor a                       ; no sweep
    ld [hl+], a
    ld a, $E2                   ; loud, fading
    ld [hl+], a
    ld a, e
    ld [hl+], a
    ld a, d
    ld [hl+], a
    ld [hl], 0
    ld hl, wSingSfx
    jp SfxPlay

; Left/right. Carry set if the bunny walked off the screen.
MoveX:
    ld a, [wJoyHeld]
    bit 4, a                    ; right
    jr nz, .right
    bit 5, a                    ; left
    jr nz, .left
    and a
    ret
.right:
    xor a
    ld [wFacing], a
    ld a, [wPlayerX]
    cp EDGE_RIGHT
    jr nc, .exitright
    inc a
    jr .try
.left:
    ld a, 1
    ld [wFacing], a
    ld a, [wPlayerX]
    and a
    jr z, .exitleft
    dec a
.try:
    ld b, a
    ld a, [wPlayerY]
    ld c, a
    call Blocked
    ccf
    ret nc                      ; blocked: stay put (carry clear)
    ld a, b
    ld [wPlayerX], a
    ld a, 1
    ld [wMoving], a
    and a
    ret
.exitright:
    ld hl, wRegionX
    inc [hl]
    xor a
    ld [wPlayerX], a
    ld a, SCROLL_RIGHT
    jp StartScroll
.exitleft:
    ld hl, wRegionX
    dec [hl]
    ld a, EDGE_RIGHT
    ld [wPlayerX], a
    ld a, SCROLL_LEFT
    jp StartScroll

; Up/down. Carry set if the bunny walked off the screen.
MoveY:
    ld a, [wJoyHeld]
    bit 7, a                    ; down
    jr nz, .down
    bit 6, a                    ; up
    jr nz, .up
    and a
    ret
.down:
    ld a, [wPlayerY]
    cp EDGE_DOWN
    jr nc, .exitdown
    inc a
    jr .try
.up:
    ld a, [wPlayerY]
    and a
    jr z, .exitup
    dec a
.try:
    ld c, a
    ld a, [wPlayerX]
    ld b, a
    call Blocked
    ccf
    ret nc
    ld a, c
    ld [wPlayerY], a
    ld a, 1
    ld [wMoving], a
    and a
    ret
.exitdown:
    ld hl, wRegionY
    inc [hl]
    xor a
    ld [wPlayerY], a
    ld a, SCROLL_DOWN
    jp StartScroll
.exitup:
    ld hl, wRegionY
    dec [hl]
    ld a, EDGE_DOWN
    ld [wPlayerY], a
    ld a, SCROLL_UP
    jp StartScroll

; Pick up the carrot if the bunny is on it.
CheckCarrot:
    ld a, [wCarrotHere]
    and a
    ret z
    ld a, [wCarrotX]
    ld b, a
    ld a, [wPlayerX]
    call Near
    ret nc
    ld a, [wCarrotY]
    ld b, a
    ld a, [wPlayerY]
    call Near
    ret nc
    xor a
    ld [wCarrotHere], a
    ld a, [wUnder]
    and a
    jr nz, TakeTreasure
    call PickCarrot
    call AddToRing
    ld hl, SfxCarrot
    call SfxPlay
    jp SaveGame

; The treasure of a room below: TREASURE_CARROTS carrots and the stars of
; TREASURE_GIFTS star gifts. The room is remembered, so its burrow closes, and
; the biome's page in the treasure album is filled.
TakeTreasure:
    ld b, TREASURE_CARROTS
.carrot:
    push bc
    call PickCarrot
    pop bc
    dec b
    jr nz, .carrot
    ld hl, wDugCount
    ld c, 8
    call AddPair
    ld a, [wTier]
    ld e, a
    ld d, 0
    ld hl, GiftStarTable
    add hl, de
    ld a, [hl]
    ld b, a
    xor a
    ld c, TREASURE_GIFTS
.stars:
    add a, b
    dec c
    jr nz, .stars
    call AddXP
    call SendGifts
    ld a, 1
    ld [wHudDirty], a
    ld a, [wBiome]              ; into the album
    ld e, a
    ld d, 0
    ld hl, wTreasures
    add hl, de
    ld a, [hl]
    and a
    jr nz, .known
    inc [hl]
    call AlbumCount
    cp NUM_BIOMES
    jr nz, .known
    ld [wFurDirty], a          ; the ninth: the bunny turns golden
    ld hl, SfxAllNine
    jr .sound
.known:
    ld hl, SfxTreasure
.sound:
    call SfxPlay
    jp SaveGame

; Pick up a dropped carrot again (once the bunny has stopped blinking).
CheckDrop:
    ld a, [wDropHere]
    and a
    ret z
    ld a, [wBlink]
    and a
    ret nz
    ld a, [wDropX]
    ld b, a
    ld a, [wPlayerX]
    call Near
    ret nc
    ld a, [wDropY]
    ld b, a
    ld a, [wPlayerY]
    call Near
    ret nc
    xor a
    ld [wDropHere], a
    call AddCarrot
    ld hl, SfxPick
    jp SfxPlay

; A carrot never picked before: it also counts toward the carrots ever picked.
PickCarrot:
    ld a, [wPickedLo]
    add a, 1
    daa
    ld b, a
    ld a, [wPickedHi]
    adc a, 0
    daa
    jr c, AddCarrot             ; stop at 9999
    ld [wPickedHi], a
    ld a, b
    ld [wPickedLo], a
    ; fall through

; One more carrot (the count is 4 BCD digits).
AddCarrot:
    ld a, [wCarrotsLo]
    add a, 1
    daa
    ld [wCarrotsLo], a
    ld a, [wCarrotsHi]
    adc a, 0
    daa
    ld [wCarrotsHi], a
    ld a, 1
    ld [wHudDirty], a
    ; a new best?
    ld a, [wBestHi]
    ld b, a
    ld a, [wCarrotsHi]
    cp b
    ret c
    jr nz, .best
    ld a, [wBestLo]
    ld b, a
    ld a, [wCarrotsLo]
    cp b
    ret c
    ret z
.best:
    ld a, [wCarrotsHi]
    ld [wBestHi], a
    ld a, [wCarrotsLo]
    ld [wBestLo], a
    ret

; Carry set if A and B are less than 10 pixels apart.
Near:
    sub b
    jr nc, .pos
    cpl
    inc a
.pos:
    cp 10
    ret

; Sprite table layout (bytes into ShadowOAM):
;   0 bunny, 8 carrot (or a room's treasure), 16 dropped carrot, 24 critters
;   (8 each), 40 critter icons (4 each), 48 balloon pop puff, 56 title arrow /
;   tree cursor, 64 shots (one object each), 88 balloon or gift, 92 level-up
;   star, 96 star burst, 120 a room's third critter, 128 its icon, 132 burrow.

; Every sprite of the play screen.
UpdateSprites:
    call DrawGift
    ld a, [wPlayerX]
    ld b, a
    ld a, [wPlayerY]
    ld c, a
    call DrawBunny
    ld a, [wBlink]              ; blinking after a bump
    and 4
    jr z, .shown
    xor a
    ld [ShadowOAM], a
    ld [ShadowOAM + 4], a
.shown:
    ld hl, ShadowOAM + 8
    ld a, [wCarrotHere]
    and a
    jr z, .nocarrot
    ld a, [wCarrotX]
    ld b, a
    ld a, [wCarrotY]
    ld c, a
    ld a, [wUnder]              ; below: the treasure
    and a
    ld de, SPR_TREASURE * 256 + $16
    jr nz, .prize
    ld de, SPR_CARROT * 256 + $11
.prize:
    call DrawBobbing
    jr .drop
.nocarrot:
    call HideTwo
.drop:
    ld hl, ShadowOAM + 16
    ld a, [wDropHere]
    and a
    jr z, .nodrop
    ld a, [wDropX]
    ld b, a
    ld a, [wDropY]
    ld c, a
    call DrawCarrotAt
    jr .burrow
.nodrop:
    call HideTwo
.burrow:
    ld hl, ShadowOAM + 132      ; the burrow, under everything else
    ld a, [wBurrowHere]
    and a
    jr z, .noburrow
    ld a, [wBurrowX]
    add a, 8
    ld b, a
    ld a, [wBurrowY]
    add a, 16
    ld c, a
    ld de, SPR_BURROW * 256 + $17   ; palette 7 / OBP1
    call TwoObjects
    jr .rest
.noburrow:
    call HideTwo
.rest:
    call DrawCritters
    ld a, [wMode]
    and a
    jp z, HideCombat
    jp DrawCombat

; A carrot at pixel (B, C) into the two objects at HL. It bobs gently.
DrawCarrotAt:
    ld de, SPR_CARROT * 256 + $11   ; palette 1 (colour) / OBP1 (grey)
    ; fall through

; Tiles D (flags E) at pixel (B, C) into the two objects at HL, bobbing gently.
DrawBobbing:
    ld a, [wFrame]
    and 32
    swap a
    rrca
    push de
    ld d, a
    ld a, c
    add a, 16
    sub d
    ld c, a
    ld a, b
    add a, 8
    ld b, a
    pop de
    jp TwoObjects

HideCarrot:
    ld hl, ShadowOAM + 8
    ; fall through

; Hide the two objects at HL.
HideTwo:
    xor a
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    ld [hl], a
    ret

; The bunny with its top-left at pixel (B, C), lifted by the hop.
DrawBunny:
    ld a, [wHop]
    ld e, a
    ld d, 0
    ld hl, HopHeight
    add hl, de
    ld a, c
    add a, 16
    sub [hl]
    ld c, a
    ld a, b
    add a, 8
    ld b, a
    ld d, SPR_BUNNY_A
    ld a, [wHop]
    and a
    jr nz, .hopframe
    ld a, [wAnim]
    and 8
    jr z, .frame
.hopframe:
    ld d, SPR_BUNNY_B
.frame:
    ld hl, ShadowOAM
    ld e, 0
    ld a, [wBubbles]            ; in a bubble: the bubble colours
    and a
    jr z, .face
    ld a, [wMode]
    and a
    jr z, .face
    ld e, 5
.face:
    ld a, [wFacing]
    and a
    jr z, TwoObjects
    set 5, e                    ; mirrored
    ; fall through

; Two 8x16 objects at HL: screen (B, C) in OAM units, tiles D..D+3, flags E.
; With the mirror flag the halves swap sides.
TwoObjects:
    ld a, c
    ld [hl+], a
    ld a, b
    ld [hl+], a
    ld a, e
    and $20
    ld a, d
    jr z, .left
    add a, 2
.left:
    ld [hl+], a
    ld a, e
    ld [hl+], a
    ld a, c
    ld [hl+], a
    ld a, b
    add a, 8
    ld [hl+], a
    ld a, e
    and $20
    ld a, d
    jr nz, .right
    add a, 2
.right:
    ld [hl+], a
    ld a, e
    ld [hl+], a
    ret

; How high the bunny is, by frames left in the hop (index 0 = on the ground).
HopHeight:
    db 0, 2, 4, 6, 7, 8, 9, 9, 10, 9, 9, 8, 7, 6, 4, 2, 0

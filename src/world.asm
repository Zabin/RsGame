; world.asm - the seeded world. Mirrors tools/worldref.py step for step.

DEF SALT_TERRAIN EQU $00
DEF SALT_BIOME   EQU $5B
DEF SALT_MUSIC   EQU $A7

; Next random number in A. 16-bit xorshift (7, 9, 8), then hi += lo.
; Keeps BC, DE, HL.
Rand:
    push bc
    push de
    ld a, [wRngHi]
    ld b, a
    ld a, [wRngLo]
    ld c, a
    ; x ^= x << 7
    ld a, b
    rrca
    and $80
    ld d, a                     ; (hi & 1) << 7
    ld a, c
    srl a
    or d
    xor b
    ld b, a
    ld a, c
    rrca
    and $80
    xor c
    ld c, a
    ; x ^= x >> 9
    ld a, b
    srl a
    xor c
    ld c, a
    ; x ^= x << 8
    ld a, b
    xor c
    ; hi += lo
    add a, c
    ld b, a
    ld [wRngHi], a
    ld a, c
    ld [wRngLo], a
    ld a, b
    pop de
    pop bc
    ret

; The generator can never start from zero.
RngFix:
    ld a, [wRngHi]
    ld b, a
    ld a, [wRngLo]
    or b
    ret nz
    ld a, $5A
    ld [wRngLo], a
    ret

; Seed the generator for place (B, C) with salt D.
RngFor:
    push bc
    ld a, [wSeedHi]
    xor d
    ld [wRngHi], a
    ld a, [wSeedLo]
    xor b
    ld [wRngLo], a
    call RngFix
    call Rand
    pop bc
    push bc
    ld a, [wRngHi]
    xor c
    ld [wRngHi], a
    call RngFix
    call Rand
    call Rand
    pop bc
    ret

; Biome of screen (B, C) into A. Biomes come in patches of 4x4 screens.
BiomeAt:
    srl b
    srl b
    srl c
    srl c
    ld d, SALT_BIOME
    call RngFor
    call Rand
    ld e, NUM_BIOMES
    jp ModE

; Build the current screen: wBiome, wCells, the carrot and whether it is still
; here, and where the critters start.
GenRegion:
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    or b
    ld a, 1
    jr z, .home
    xor a
.home:
    ld [wIsHome], a
    xor a
    ld [wGiant], a
    call BiomeAt
    ld [wBiome], a
    ld a, [wUnder]              ; in the room below this screen
    and a
    jp nz, GenRoom
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    ld d, SALT_TERRAIN
    call RngFor
    ; this biome's chances
    ld a, [wBiome]
    ld e, a
    ld d, 0
    ld hl, ObstacleChance
    add hl, de
    ld a, [hl]
    ld [wTmp], a
    ld hl, DecorThreshold
    add hl, de
    ld a, [hl]
    ld [wTmp + 1], a
    ld hl, wCells
    ld de, PocketMask
    ld b, 80
.cell:
    call Rand
    ld c, a
    ld a, [de]                  ; 1 if obstacles may go here
    inc de
    and a
    jr z, .notpocket
    ld a, [wTmp]
    ld c, c
    push bc
    ld b, a
    ld a, c
    cp b                        ; v < chance?
    pop bc
    jr nc, .notpocket
    ld a, c
    and 1
    add a, 2
    jr .store
.notpocket:
    ld a, [wTmp + 1]
    push bc
    ld b, a
    ld a, c
    cp b                        ; v >= threshold?
    pop bc
    ld a, 1
    jr nc, .store
    xor a
.store:
    ld [hl+], a
    dec b
    jr nz, .cell
    ld a, [wMode]               ; Adventure: wall off the sides the world maze closes
    and a
    ld a, 15
    jr z, .sides
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    call ScreenSides
.sides:
    ld [wSides], a
    call WallIn
    call ClampIn
    ; the carrot: a random cell, moved on to the next walkable one
    call Rand
    ld e, 80
    call ModE
.find:
    ld c, a
    ld e, a
    ld d, 0
    ld hl, wCells
    add hl, de
    ld a, [hl]
    cp 2
    jr c, .found
    ld a, c
    inc a
    cp 80
    jr c, .find
    xor a
    jr .find
.found:
    ld a, c
    ld [wCarrotCell], a
    ; pixel position: column x16, row x16
    ld e, 10
    ld b, 0
.div:
    cp e
    jr c, .divdone
    sub e
    inc b
    jr .div
.divdone:
    swap a
    ld [wCarrotX], a
    ld a, b
    swap a
    ld [wCarrotY], a
    ; still here unless this screen is in the ring of recent pickups
    call FindInRing
    ld a, 0
    jr c, .gone
    inc a
.gone:
    ld [wCarrotHere], a
    call GenBurrow
    jp GenCritters

; Adventure: every dead end of the world maze (but home) has a burrow, on a
; walkable block inside the ring, not the carrot's. It is closed once its
; room's treasure is taken. Mirrors worldref.burrow().
GenBurrow:
    xor a
    ld [wBurrowHere], a
    ld a, [wMode]
    and a
    ret z
    ld a, [wSides]
    call OneWay
    ret nz
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    or b
    ret z
    ld d, SALT_BURROW
    call RngFor
    call Rand
    ld e, 80
    call ModE
.try:
    ld c, a
    call BurrowCellOk
    jr c, .ok
    ld a, c
    inc a
    cp 80
    jr c, .try
    xor a
    jr .try
.ok:
    ld a, c
    call CellXY
    ld a, d
    ld [wBurrowX], a
    ld a, e
    ld [wBurrowY], a
    ld hl, wDugCount            ; open unless its treasure is taken
    call FindPair
    ret c
    ld a, 1
    ld [wBurrowHere], a
    ret

; Carry set if block C may hold the burrow: walkable, inside the ring and not
; the carrot's. Keeps C.
BurrowCellOk:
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
    ld a, [wCarrotCell]
    cp c
    jr z, .no
    ld e, c
    ld d, 0
    ld hl, wCells
    add hl, de
    ld a, [hl]
    cp 2
    jr nc, .no
    scf
    ret
.no:
    and a
    ret

; Block A into pixels: D = x, E = y (its top-left).
CellXY:
    call CellRowCol
    swap a
    ld d, a
    ld a, b
    swap a
    ld e, a
    ret

; The room under the current screen's burrow: a wall all round, six pillars
; each with an arm to the right or below, a few decorations, the way up in one
; inside corner and the treasure in the opposite one. Mirrors worldref.room().
GenRoom:
    call HowFar                 ; far from home, some rooms hold a giant
    cp GIANT_FAR
    jr c, .small
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    ld d, SALT_GIANT
    call RngFor
    call Rand
    ld e, GIANT_ODDS
    call ModE
    and a
    jr nz, .small
    inc a
    ld [wGiant], a
.small:
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    ld d, SALT_DEEP
    call RngFor
    ld hl, wCells
    ld c, 0
.cell:
    ld a, c
    call CellRowCol             ; B = row, A = column
    and a
    jr z, .wall
    cp 9
    jr z, .wall
    ld a, b
    and a
    jr z, .wall
    cp 7
    jr z, .wall
    call Rand
    cp 256 - DEEP_DECOR
    ld a, 1
    jr nc, .store
    xor a
    jr .store
.wall:
    ld a, 3
.store:
    ld [hl+], a
    inc c
    ld a, c
    cp 80
    jr nz, .cell
    ld hl, DeepPillars
    ld b, 6
.pillar:
    push bc
    ld a, [hl+]
    push hl
    ld e, a
    ld d, 0
    ld hl, wCells
    add hl, de
    call Rand
    and 1
    ld de, 1                    ; its arm: right ...
    jr nz, .arm
    ld de, 10                   ; ... or below
.arm:
    ld a, [wGiant]              ; a giant needs the space: no pillars
    and a
    jr nz, .open
    ld [hl], 2
    add hl, de
    ld [hl], 2
.open:
    pop hl
    pop bc
    dec b
    jr nz, .pillar
    call Rand                   ; which corner is the way up
    and 3
    ld c, a
    ld e, a
    ld d, 0
    ld hl, DeepCorners
    add hl, de
    ld a, [hl]
    ld [wTmp], a                ; the way up
    ld a, 3
    sub c
    ld e, a
    ld hl, DeepCorners
    add hl, de
    ld a, [hl]
    ld [wCarrotCell], a         ; the treasure
    ld e, a
    ld hl, wCells
    add hl, de
    ld [hl], 0
    ld a, [wTmp]
    ld e, a
    ld hl, wCells
    add hl, de
    ld [hl], 0
    call CellXY
    ld a, d
    ld [wBurrowX], a
    ld a, e
    ld [wBurrowY], a
    ld a, 1
    ld [wBurrowHere], a
    ld a, [wCarrotCell]
    call CellXY
    ld a, d
    ld [wCarrotX], a
    ld a, e
    ld [wCarrotY], a
    ld hl, wDugCount            ; the treasure, unless it is taken
    call FindPair
    ld a, 0
    jr c, .taken
    inc a
.taken:
    ld [wCarrotHere], a
    jp GenCritters

; Z set if A has exactly one side open: a dead end.
OneWay:
    and a
    jr z, .none
    ld b, a
    dec a
    and b
    ret
.none:
    inc a
    ret

; The open sides of screen (B, C) in A: E 1, S 2, W 4, N 8. Builds the world
; maze of its block (wMazes) if it is not there yet, and leaves the generator
; as it was. Mirrors worldref.open_sides().
ScreenSides:
    ld a, [wRngHi]
    ld d, a
    ld a, [wRngLo]
    ld e, a
    push de
    ld a, b
    ld [wSideX], a
    ld a, c
    ld [wSideY], a
    and 7
    add a, a
    add a, a
    add a, a
    ld d, a
    ld a, b
    and 7
    add a, d
    ld [wSideI], a              ; its place in the block, row x8 + column
    xor a
    ld [wSideOut], a
    call SideBlock
    call BlockMaze
    ld a, [wSideX]              ; east
    and 7
    cp 7
    jr z, .egap
    ld a, [wSideI]
    call MazeAt
    ld a, [hl]
    and 1
    jr .e
.egap:
    call SideBlock
    call Gaps
    ld a, [wSideY]
    and 7
    ld b, d
    call BitIn
.e:
    ld b, 1
    call .mark
    ld a, [wSideY]              ; south
    and 7
    cp 7
    jr z, .sgap
    ld a, [wSideI]
    call MazeAt
    ld a, [hl]
    and 2
    jr .s
.sgap:
    call SideBlock
    call Gaps
    ld a, [wSideX]
    and 7
    ld b, e
    call BitIn
.s:
    ld b, 2
    call .mark
    ld a, [wSideX]              ; west
    and 7
    jr z, .wgap
    ld a, [wSideI]
    dec a
    call MazeAt
    ld a, [hl]
    and 1
    jr .w
.wgap:
    call SideBlock
    dec b
    call Gaps
    ld a, [wSideY]
    and 7
    ld b, d
    call BitIn
.w:
    ld b, 4
    call .mark
    ld a, [wSideY]              ; north
    and 7
    jr z, .ngap
    ld a, [wSideI]
    sub 8
    call MazeAt
    ld a, [hl]
    and 2
    jr .n
.ngap:
    call SideBlock
    dec c
    call Gaps
    ld a, [wSideX]
    and 7
    ld b, e
    call BitIn
.n:
    ld b, 8
    call .mark
    pop de
    ld a, d
    ld [wRngHi], a
    ld a, e
    ld [wRngLo], a
    ld a, [wSideOut]
    ret
.mark:                          ; A not 0: that side (B) is open
    and a
    ret z
    ld a, [wSideOut]
    or b
    ld [wSideOut], a
    ret

; B, C = the block of ScreenSides' screen.
SideBlock:
    ld a, [wSideX]
    srl a
    srl a
    srl a
    ld b, a
    ld a, [wSideY]
    srl a
    srl a
    srl a
    ld c, a
    ret

; The gaps out of block (B, C), each taken mod 32: D = the rows open on its
; east side, E = the columns open on its south side, one or two of each.
; Mirrors worldref.block_gaps().
Gaps:
    ld a, b
    and 31
    ld b, a
    ld a, c
    and 31
    ld c, a
    ld d, SALT_GAP
    call RngFor
    call .two
    push af
    call .two
    ld e, a
    pop af
    ld d, a
    ret
.two:
    call Rand
    and 7
    call Bit
    ld b, a
    call Rand
    and 7
    call Bit
    or b
    ret

; A = 1 << A. Keeps BC, DE.
Bit:
    push hl
    ld hl, Bits
    add a, l
    ld l, a
    adc a, h
    sub l
    ld h, a
    ld a, [hl]
    pop hl
    ret

Bits:
    db 1, 2, 4, 8, 16, 32, 64, 128

; A = B & (1 << A): is that row or column one of the gaps?
BitIn:
    call Bit
    and b
    ret

; A mod C, for C = 1-4 (the ways on), quicker than ModE. Keeps BC, HL.
ModWays:
    ld e, a
    ld a, c
    dec a
    ret z                       ; one way: 0 (A = 0)
    cp 2
    jr z, .three
    and e                       ; two or four ways: a mask (1 or 3)
    ret
.three:
    ld a, e
.big:
    cp 48
    jr c, .small
    sub 48
    jr .big
.small:
    cp 3
    ret c
    sub 3
    jr .small

; HL = the byte of screen A of the block in use. Keeps BC, DE.
MazeAt:
    ld hl, wMazeBase
    push af
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    pop af
    add a, l
    ld l, a
    adc a, h
    sub l
    ld h, a
    ret

; A = screen A of the block one step in way D (0 east, 1 south, 2 west,
; 3 north). Keeps BC, DE, HL.
MazeStep:
    push hl
    push af
    ld hl, MazeSteps
    ld a, l
    add a, d
    ld l, a
    adc a, h
    sub l
    ld h, a
    pop af
    add a, [hl]
    pop hl
    ret

MazeSteps:
    db 1, 8, $FF, $F8

; The world maze of block (B, C) into its slot of wMazes (wMazeBase), unless
; it is there already: a recursive backtracker from a random screen (the way
; back kept in each screen's byte, so no stack), then each closed wall inside
; the block opened again with chance WORLD_LOOPS / 256. Mirrors
; worldref.block_maze(). Making one takes about three frames.
BlockMaze:
    ld a, c                     ; the slot: x & 1, y & 1
    and 1
    add a, a
    ld e, a
    ld a, b
    and 1
    add a, e
    ld e, a                     ; x64 for its bytes, x5 for its key
    push de
    swap a
    add a, a
    add a, a
    ld hl, wMazes
    add a, l
    ld l, a
    adc a, h
    sub l
    ld h, a
    ld a, l
    ld [wMazeBase], a
    ld a, h
    ld [wMazeBase + 1], a
    pop de
    ld a, e
    add a, a
    add a, a
    add a, e
    ld hl, wMazeKeys
    add a, l
    ld l, a
    adc a, h
    sub l
    ld h, a
    push hl
    ld a, [hl+]
    and a
    jr z, .make
    ld a, [wSeedHi]
    cp [hl]
    jr nz, .make
    inc hl
    ld a, [wSeedLo]
    cp [hl]
    jr nz, .make
    inc hl
    ld a, b
    cp [hl]
    jr nz, .make
    inc hl
    ld a, c
    cp [hl]
    jr nz, .make
    pop hl
    ret
.make:
    pop hl
    push hl
    ld a, 1
    ld [hl+], a
    ld a, [wSeedHi]
    ld [hl+], a
    ld a, [wSeedLo]
    ld [hl+], a
    ld a, b
    ld [hl+], a
    ld [hl], c
    pop hl
    ld d, SALT_WORLD
    call RngFor
    xor a
    call MazeAt
    ld b, 64
    xor a
.clear:
    ld [hl+], a
    dec b
    jr nz, .clear
    call Rand
    and 63
    ld [wMazeStart], a
    ld [wMazeCur], a
    call MazeAt
    set 2, [hl]
.step:
    ld a, [wMazeCur]
    ld b, a                     ; B = here, C = how many ways on
    ld c, 0
    and 7
    cp 7
    jr z, .noeast
    ld a, b
    inc a
    ld d, 0
    call .way
.noeast:
    ld a, b
    cp 56
    jr nc, .nosouth
    add a, 8
    ld d, 1
    call .way
.nosouth:
    ld a, b
    and 7
    jr z, .nowest
    ld a, b
    dec a
    ld d, 2
    call .way
.nowest:
    ld a, b
    cp 8
    jr c, .nonorth
    sub 8
    ld d, 3
    call .way
.nonorth:
    ld a, c
    and a
    jr z, .back
    call Rand
    call ModWays
    ld e, a
    ld d, 0
    ld hl, wMazeWays
    add hl, de
    ld d, [hl]                  ; the way taken
    ld a, b
    call MazeStep
    ld [wMazeCur], a
    ld c, a                     ; C = the screen it leads to
    ld a, d
    cp 2
    jr nc, .fromnext
    ld a, b                     ; east or south: a bit of here
    call MazeAt
    ld a, d
    inc a
    or [hl]
    ld [hl], a
    jr .seen
.fromnext:
    ld a, c                     ; west or north: a bit of the next one
    call MazeAt
    ld a, d
    dec a
    or [hl]
    ld [hl], a
.seen:
    ld a, c
    call MazeAt
    ld a, d
    xor 2                       ; the way back
    swap a
    or 4                        ; seen
    or [hl]
    ld [hl], a
    jp .step
.back:
    ld a, [wMazeStart]
    cp b
    jr z, .loops
    ld a, b
    call MazeAt
    ld a, [hl]
    swap a
    and 3
    ld d, a
    ld a, b
    call MazeStep
    ld [wMazeCur], a
    jp .step
.way:                           ; screen A, way D: a way on if not seen yet
    call MazeAt
    bit 2, [hl]
    ret nz
    ld hl, wMazeWays
    ld a, l
    add a, c
    ld l, a
    adc a, h
    sub l
    ld h, a
    ld [hl], d
    inc c
    ret
.loops:
    ld c, 0
.loop:
    ld a, c
    call MazeAt
    ld a, c
    and 7
    cp 7
    jr z, .south
    bit 0, [hl]
    jr nz, .south
    call Rand
    cp WORLD_LOOPS
    jr nc, .south
    set 0, [hl]
.south:
    ld a, c
    cp 56
    jr nc, .next
    bit 1, [hl]
    jr nz, .next
    call Rand
    cp WORLD_LOOPS
    jr nc, .next
    set 1, [hl]
.next:
    inc c
    ld a, c
    cp 64
    jr nz, .loop
    ret

; Walls along the closed sides (A = the open sides) of wCells, and the pocket
; cells beside each cleared, so every pocket cell still touches open ground.
; Mirrors worldref.wall_in().
WallIn:
    ld c, a
    ld hl, WallLists
    ld b, 4
.side:
    ld a, [hl+]
    and c
    ld d, a                     ; 0: this side is closed
.edge:
    ld a, [hl+]
    cp $FF
    jr z, .pocket
    inc d
    dec d
    jr nz, .edge
    push hl
    call CellPtr
    ld [hl], WALL_KIND
    pop hl
    jr .edge
.pocket:
    ld a, [hl+]
    cp $FF
    jr z, .done
    inc d
    dec d
    jr nz, .pocket
    push hl
    call CellPtr
    ld a, [hl]
    cp 2
    jr c, .keep
    ld [hl], 0
.keep:
    pop hl
    jr .pocket
.done:
    dec b
    jr nz, .side
    ret

; HL = wCells + A. Keeps BC, DE.
CellPtr:
    ld hl, wCells
    add a, l
    ld l, a
    adc a, h
    sub l
    ld h, a
    ret

WallLists:                      ; the side's bit, its edge, the pocket cells beside it
    db 8, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, $FF, 11, 12, 13, 16, 17, 18, $FF
    db 2, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, $FF, 61, 62, 63, 66, 67, 68, $FF
    db 4, 0, 10, 20, 30, 40, 50, 60, 70, $FF, 11, 21, 51, 61, $FF
    db 1, 9, 19, 29, 39, 49, 59, 69, 79, $FF, 18, 28, 58, 68, $FF

; Keep the bunny off a wall along a closed side: on the way in from a
; neighbour it may stand where the wall is, by the corner.
ClampIn:
    ld a, [wSides]
    ld b, a
    bit 3, b                    ; north: feet below row 0
    jr nz, .south
    ld a, [wPlayerY]
    cp 10
    jr nc, .south
    ld a, 10
    ld [wPlayerY], a
.south:
    bit 1, b
    jr nz, .west
    ld a, [wPlayerY]
    cp 97
    jr c, .west
    ld a, 96
    ld [wPlayerY], a
.west:
    bit 2, b
    jr nz, .east
    ld a, [wPlayerX]
    cp 13
    jr nc, .east
    ld a, 13
    ld [wPlayerX], a
.east:
    bit 0, b
    ret nz
    ld a, [wPlayerX]
    cp 132
    ret c
    ld a, 131
    ld [wPlayerX], a
    ret

; Carry set if the current screen is in the ring.
FindInRing:
    ld hl, wRingCount
    ; fall through

; Carry set if the current screen is in the list at HL (count, next, pairs).
FindPair:
    ld a, [hl+]
    inc hl                      ; past "next": HL = the pairs
    and a
    ret z                       ; carry is clear after "and"
    ld b, a
.loop:
    ld a, [wRegionX]
    cp [hl]
    inc hl
    jr nz, .next
    ld a, [wRegionY]
    cp [hl]
    jr nz, .next
    scf
    ret
.next:
    inc hl
    dec b
    jr nz, .loop
    and a
    ret

; Remember that the current screen's carrot is gone (keeps the last 16).
AddToRing:
    ld hl, wRingCount
    ld c, 16
    ; fall through

; Add the current screen to the list at HL (count, next, pairs), which keeps
; the last C screens.
AddPair:
    push hl
    inc hl
    ld a, [hl+]                 ; next; HL = the pairs
    add a, a
    ld e, a
    ld d, 0
    add hl, de
    ld a, [wRegionX]
    ld [hl+], a
    ld a, [wRegionY]
    ld [hl], a
    pop hl
    inc hl
    ld a, [hl]
    inc a
    cp c
    jr c, .wrap
    xor a
.wrap:
    ld [hl-], a
    ld a, [hl]
    cp c
    ret nc
    inc a
    ld [hl], a
    ret

; Block kind under pixel (B, C) in A.
CellAt:
    ld a, c
    and $F0                     ; row x 16
    srl a                       ; row x 8
    ld e, a
    srl a
    srl a                       ; row x 2
    add a, e                    ; row x 10
    ld e, a
    ld a, b
    swap a
    and $0F                     ; column
    add a, e
    ld e, a
    ld d, 0
    ld hl, wCells
    add hl, de
    ld a, [hl]
    ret

; Carry set if the bunny's feet at sprite position (B, C) touch an obstacle.
; The feet box is x+3..x+12, y+6..y+15.
Blocked:
    push bc
    ld a, b
    add a, 3
    ld b, a
    ld a, c
    add a, 6
    ld c, a
    call .corner
    jr c, .done
    ld a, b
    add a, 9
    ld b, a
    call .corner
    jr c, .done
    ld a, c
    add a, 9
    ld c, a
    call .corner
    jr c, .done
    ld a, b
    sub 9
    ld b, a
    call .corner
.done:
    pop bc
    ret
.corner:
    push bc
    call CellAt
    pop bc
    cp 2
    ccf                         ; carry = kind >= 2
    ret

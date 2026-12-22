; world.asm - the seeded world. Mirrors tools/worldref.py step for step.

DEF SALT_TERRAIN EQU $00
DEF SALT_BIOME   EQU $5B
DEF SALT_MUSIC   EQU $A7
DEF SALT_MAZE    EQU $6E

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
    call GenMaze                ; Adventure: maybe a hedge maze, the carrot inside
    ld a, [wCarrotCell]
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

; Adventure: on about 1 screen in BURROW_ODDS (never the first, never a maze)
; a burrow on a walkable block inside the ring, not the carrot's. It is closed
; once its room's treasure is taken. Mirrors worldref.burrow().
GenBurrow:
    xor a
    ld [wBurrowHere], a
    ld a, [wMode]
    and a
    ret z
    ld a, [wIsMaze]
    and a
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
    ld e, BURROW_ODDS
    call ModE
    and a
    ret nz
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
    xor a
    ld [wIsMaze], a
    ld hl, wDugCount            ; the treasure, unless it is taken
    call FindPair
    ld a, 0
    jr c, .taken
    inc a
.taken:
    ld [wCarrotHere], a
    jp GenCritters

; Adventure: on some screens (never the very first) the inside is cleared of
; obstacles and a 7x5 hedge maze of six rooms goes in, with a gate at its top
; and bottom and the carrot in one of the rooms. Mirrors worldref.maze().
GenMaze:
    xor a
    ld [wIsMaze], a
    ld a, [wMode]
    and a
    ret z
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    ld c, a
    or b
    ret z
    ld d, SALT_MAZE
    call RngFor
    call Rand
    ld b, a
    ld a, [wBiome]
    ld e, a
    ld d, 0
    ld hl, MazeChance
    add hl, de
    ld a, b
    cp [hl]
    ret nc
    ld a, 1
    ld [wIsMaze], a
    call Rand                   ; where it sits and what it is made of
    ld b, a
    and 1
    inc a                       ; first row 1 or 2: x10
    ld c, a
    add a, a
    add a, a
    add a, c
    add a, a
    ld c, a
    ld a, b
    srl a
    and 1
    inc a                       ; first column 1 or 2
    add a, c
    ld [wTmp + 2], a            ; the maze's top-left cell
    ld a, b
    srl a
    srl a
    and 1
    add a, 2
    ld [wTmp + 3], a            ; its wall: obstacle kind 2 or 3
    ld hl, wCells               ; no other obstacles on this screen
    ld b, 80
.clear:
    ld a, [hl]
    cp 2
    jr c, .keep
    xor a
    ld [hl], a
.keep:
    inc hl
    dec b
    jr nz, .clear
    ld d, 0                     ; the block of wall
.wrow:
    ld e, 0
.wcol:
    push de
    call MazeAt
    ld a, [wTmp + 3]
    ld [hl], a
    pop de
    inc e
    ld a, e
    cp 7
    jr c, .wcol
    inc d
    ld a, d
    cp 5
    jr c, .wrow
    xor a                       ; the rooms, each opened east or south
    ld [wTmp + 4], a            ; room row i
.ri:
    xor a
    ld [wTmp + 5], a            ; room column j
.rj:
    ld a, [wTmp + 4]
    add a, a
    inc a
    ld d, a
    ld a, [wTmp + 5]
    add a, a
    inc a
    ld e, a
    push de
    call MazeAt
    ld [hl], 0
    pop de
    ld a, [wTmp + 4]
    and a
    jr z, .top
    ld a, [wTmp + 5]            ; bottom row: east, except the last room
    cp 2
    jr z, .roomdone
    jr .east
.top:
    ld a, [wTmp + 5]            ; right column: south
    cp 2
    jr z, .south
    call Rand
    and 1
    jr z, .south
.east:
    inc e
    jr .open
.south:
    inc d
.open:
    call MazeAt
    ld [hl], 0
.roomdone:
    ld hl, wTmp + 5
    inc [hl]
    ld a, [hl]
    cp 3
    jr c, .rj
    ld hl, wTmp + 4
    inc [hl]
    ld a, [hl]
    cp 2
    jr c, .ri
    ld d, 0                     ; a gate at the top and one at the bottom
    call .gate
    ld d, 4
    call .gate
    call Rand                   ; the carrot in one of the rooms
    ld e, 6
    call ModE
    ld d, 1
    cp 3
    jr c, .crow
    sub 3
    ld d, 3
.crow:
    add a, a
    inc a
    ld e, a
    call MazeAt
    ld [wCarrotCell], a
    ret
.gate:
    call Rand
    ld e, 3
    call ModE
    add a, a
    inc a
    ld e, a
    call MazeAt
    ld [hl], 0
    ret

; Cell (row D, column E) of the maze: its index in A, and HL = its place in wCells.
MazeAt:
    ld a, d
    add a, a
    add a, a
    add a, d
    add a, a                    ; x10
    add a, e
    ld hl, wTmp + 2
    add a, [hl]
    ld e, a
    ld d, 0
    ld hl, wCells
    add hl, de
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

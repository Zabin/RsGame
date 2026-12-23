; scroll.asm - smooth scrolling to the next screen.
;
; The 32x32-tile background map holds the screen (20x16 tiles) at an origin
; (wOrgRow, wOrgCol). Walking off an edge places the next screen beside it
; (wNewRow, wNewCol) and scrolls over to it, 4 pixels a frame. The new screen
; is drawn a few blocks at a time in VBlank ("jobs"): each job has a scroll
; amount it must wait for (so it never overwrites old blocks still on screen,
; since 20 + 20 columns do not fit in 32) and a deadline (it must be drawn
; before it scrolls into view). Into a different biome the tiles and colours
; change, so there the screen is redrawn with the LCD off, as before.

DEF SCROLL_RIGHT EQU 1
DEF SCROLL_LEFT  EQU 2
DEF SCROLL_DOWN  EQU 3
DEF SCROLL_UP    EQU 4
DEF SCROLL_STEP  EQU 4

; Draw block kind A at map tile (B = row, C = column), both even.
; Keeps BC and DE.
DrawBlock:
    push de
    ld e, a
    ld a, b
    and 7
    swap a
    add a, a                    ; (row & 7) * 32
    or c
    ld l, a
    ld a, b
    srl a
    srl a
    srl a
    add a, HIGH(MAP0)
    ld h, a
    ld a, e
    add a, a
    add a, a
    add a, BLOCK_TILES
    ld [hl+], a                 ; top-left
    inc a
    ld [hl-], a                 ; top-right
    inc a
    ld d, a
    push hl
    ld a, l
    add a, 32
    ld l, a
    jr nc, .samepage
    inc h
.samepage:
    ld a, d
    ld [hl+], a                 ; bottom-left
    inc a
    ld [hl-], a                 ; bottom-right
    ; attributes: palette = kind + 1, in VRAM bank 1 (Game Boy Color only:
    ; on the original there is no bank 1 and they would land on the tiles)
    ld a, [wIsCGB]
    cp $11
    jr nz, .grey
    ld a, 1
    ldh [rVBK], a
    ld a, e
    inc a                       ; kinds 0-3: palettes 1-4
    cp 5
    jr c, .pal
    inc a                       ; kinds 4-5 (a border): palettes 6-7
    cp 8
    jr c, .pal
    ld a, 2                     ; the garden's flowers: the decorations' palette
.pal:
    ld [hl+], a
    ld [hl], a
    pop hl
    ld [hl+], a
    ld [hl], a
    xor a
    ldh [rVBK], a
    pop de
    ret
.grey:
    pop hl
    pop de
    ret

; Draw E blocks of wDrawCells starting at cell D, at map tile (B, C). After each
; block the cell moves on by wRunDCell and the tile by (wRunDR, wRunDC).
DrawRun:
    push de
    ld hl, wDrawCells
    ld a, d
    add a, l
    ld l, a
    jr nc, .nc
    inc h
.nc:
    ld a, [hl]
    call DrawBlock
    pop de
    ld a, [wRunDCell]
    add a, d
    ld d, a
    ld a, [wRunDR]
    add a, b
    and 31
    ld b, a
    ld a, [wRunDC]
    add a, c
    and 31
    ld c, a
    dec e
    jr nz, DrawRun
    ret

; Draw the whole screen at the origin (LCD off).
DrawRegion:
    ld a, 1
    ld [wRunDCell], a
    xor a
    ld [wRunDR], a
    ld a, 2
    ld [wRunDC], a
    ld a, [wOrgRow]
    ld b, a
    ld d, 0
.row:
    push bc
    ld a, [wOrgCol]
    ld c, a
    ld e, 10
    call DrawRun                ; leaves D at the next row's first cell
    pop bc
    ld a, b
    add a, 2
    and 31
    ld b, a
    ld a, d
    cp 80
    jr nz, .row
    ret

; Job A of the current scroll into wJobK (block column or row of the new
; screen), wJobH (which part of it), wJobMin (scroll needed first) and wJobDl
; (deadline). A column is drawn in two parts of 4 blocks, a row in four
; parts of 3, 3, 2 and 2 (4 blocks do not always fit in one VBlank). 16 * k is
; "swap k" for k < 16.
JobInfo:
    ld b, a
    ld a, [wScrollDir]
    cp SCROLL_DOWN
    jr nc, .thirds
    ld a, b
    and 1
    ld [wJobH], a
    srl b                       ; B = column number
    jr .parted
.thirds:
    ld a, b
    and 3
    ld [wJobH], a
    srl b
    srl b                       ; B = row number
.parted:
    xor a
    ld [wJobMin], a
    ld a, [wScrollDir]
    cp SCROLL_LEFT
    jr z, .left
    cp SCROLL_DOWN
    jr z, .down
    cp SCROLL_UP
    jr z, .up
    ; right: columns 0..9; min 16k - 80, deadline 16k
    ld a, b
    ld [wJobK], a
    swap a
    ld [wJobDl], a
    sub 80
    ret c
    ld [wJobMin], a
    ret
.left:                          ; columns 9..0; min 64 - 16k, deadline 144 - 16k
    ld a, 9
    sub b
    ld [wJobK], a
    swap a
    ld c, a
    ld a, 144
    sub c
    ld [wJobDl], a
    ld a, 64
    sub c
    ret c
    ld [wJobMin], a
    ret
.down:                          ; rows 0..7; deadline 16k
    ld a, b
    ld [wJobK], a
    swap a
    ld [wJobDl], a
    ret
.up:                            ; rows 7..0; deadline 112 - 16k
    ld a, 7
    sub b
    ld [wJobK], a
    swap a
    ld c, a
    ld a, 112
    sub c
    ld [wJobDl], a
    ret

; Game logic: work out the next part of the new screen (wJobReady and the
; DrawRun arguments), so that VBlank only has to draw it.
PrepJob:
    xor a
    ld [wJobReady], a
    ld a, [wJobCount]
    ld b, a
    ld a, [wJobIdx]
    cp b
    ret z
    call JobInfo
.go:
    ld a, [wScrollDir]
    cp SCROLL_DOWN
    jr nc, .rows
    ; a half column: 4 blocks down column k
    ld a, 10
    ld [wRunDCell], a
    ld a, 2
    ld [wRunDR], a
    xor a
    ld [wRunDC], a
    ld a, [wJobH]
    and a
    ld a, 0
    jr z, .toph
    ld a, 40
.toph:
    ld d, a
    ld a, [wJobK]
    add a, d
    ld d, a                     ; cell = h * 40 + k
    ld a, [wJobH]
    and a
    ld a, 0
    jr z, .toprow
    ld a, 8
.toprow:
    ld b, a
    ld a, [wNewRow]
    add a, b
    and 31
    ld b, a
    ld a, [wJobK]
    add a, a
    ld c, a
    ld a, [wNewCol]
    add a, c
    and 31
    ld c, a
    ld e, 4
    jr .draw
.rows:
    ; a quarter of a row: blocks 0-2, 3-5, 6-7 or 8-9 of row k
    ld a, 1
    ld [wRunDCell], a
    xor a
    ld [wRunDR], a
    ld a, 2
    ld [wRunDC], a
    ld hl, RowParts
    ld a, [wJobH]
    add a, a
    add a, l
    ld l, a
    jr nc, .ncp
    inc h
.ncp:
    ld a, [hl+]                 ; first block
    ld e, [hl]                  ; how many
    ld c, a
    ld a, [wJobK]
    ld b, a
    add a, a
    add a, a
    add a, b
    add a, a                    ; k * 10
    add a, c
    ld d, a
    ld a, c                     ; tile column = new origin + 2 * first block
    add a, a
    ld c, a
    ld a, [wNewCol]
    add a, c
    and 31
    ld c, a
    ld a, [wJobK]
    add a, a
    ld b, a
    ld a, [wNewRow]
    add a, b
    and 31
    ld b, a
.draw:
    ld a, d
    ld [wJobD], a
    ld a, e
    ld [wJobE], a
    ld a, b
    ld [wJobB], a
    ld a, c
    ld [wJobC], a
    ld a, 1
    ld [wJobReady], a
    ret

; In VBlank: draw the prepared part of the new screen if it is time.
ScrollJob:
    ld a, [wScrollDir]
    and a
    ret z
    ld a, [wLoadA]              ; first the next biome's ground for a border
    and a
    jr z, .noloada
    dec a
    ld [wLoadA], a
    ld c, a
    ld a, [wSlotA]
    dec a
    ld b, 0
    call LoadSlotPart
    jr .done
.noloada:
    ld a, [wLoadB]
    and a
    jr z, .noloadb
    dec a
    ld [wLoadB], a
    ld c, a
    ld a, [wSlotB]
    dec a
    ld b, 1
    call LoadSlotPart
    jr .done
.noloadb:
    ld a, [wJobReady]
    and a
    ret z
    ld a, [wScrollS]
    ld b, a
    ld a, [wJobMin]
    cp b
    jr z, .go
    ret nc                      ; old blocks there are still on screen
.go:
    xor a
    ld [wJobReady], a
    ld a, [wJobD]
    ld d, a
    ld a, [wJobE]
    ld e, a
    ld a, [wJobB]
    ld b, a
    ld a, [wJobC]
    ld c, a
    call DrawRun
    ld hl, wJobIdx
    inc [hl]
.done:
    ldh a, [rLY]                ; for the tests: did it finish inside VBlank?
    cp 144
    ret nc
    ld a, 1
    ld [wJobLate], a
    ret

RowParts:
    db 0, 3, 3, 3, 6, 2, 8, 2

; Walked off an edge in direction A: scroll to the next screen (already in
; wRegionX/Y, with the bunny's new place in wPlayerX/Y). Carry set.
StartScroll:
    ld [wScrollDir], a
    ld a, [wBiome]
    ld [wOldBiome], a
    ld a, [wIsHome]
    ld [wOldHome], a
    call GenRegion
    ld a, [wOldHome]            ; to or from home: the garden has its own colours
    ld b, a
    ld a, [wIsHome]
    or b
    jr nz, .redraw
    ld a, [wOldBiome]
    ld b, a
    ld a, [wBiome]
    cp b
    jr z, .same
.redraw:
    xor a                       ; another biome: redraw with the LCD off
    ld [wScrollDir], a
    call EnterRegion
    scf
    ret
.same:
    ld a, [wNeedA]              ; the borders of the new screen
    ld [wOldNeedA], a
    ld a, [wNeedB]
    ld [wOldNeedB], a
    call FringeNeeds
    ; both screens show a border in the same slot, but of different biomes:
    ; there is one palette for it, so redraw at once (rare)
    ld a, [wOldNeedA]
    ld b, a
    ld a, [wNeedA]
    call SlotClash
    jr c, .redraw
    ld a, [wOldNeedB]
    ld b, a
    ld a, [wNeedB]
    call SlotClash
    jr c, .redraw
    ld a, [wNeedA]              ; load a border's ground before the first part
    and a
    jr z, .queueb
    ld hl, wSlotA
    cp [hl]
    jr z, .queueb
    ld [hl], a
    ld a, 3
    ld [wLoadA], a
.queueb:
    ld a, [wNeedB]
    and a
    jr z, .queued
    ld hl, wSlotB
    cp [hl]
    jr z, .queued
    ld [hl], a
    ld a, 3
    ld [wLoadB], a
.queued:
    call MakeDrawCells
    ld a, [wBiome]
    ld b, a
    ld a, [wMusBiome]           ; keep the tune right for this seed and biome
    cp b
    ld a, b
    call nz, StartMelody
    xor a
    ld [wScrollS], a
    ld [wJobIdx], a
    ld [wDropHere], a
    ld [wKnock], a
    ld [wBlink], a
    ld [wBalState], a
    ld a, [wOrgRow]
    ld [wNewRow], a
    ld a, [wOrgCol]
    ld [wNewCol], a
    ld a, [wScrollDir]
    cp SCROLL_DOWN
    jr nc, .vertical
    ld b, 20                    ; right: 20 columns on
    cp SCROLL_RIGHT
    jr z, .cols
    ld b, 12                    ; left: 20 back is 12 on, mod 32
.cols:
    ld a, [wNewCol]
    add a, b
    and 31
    ld [wNewCol], a
    ld a, 20
    ld [wJobCount], a
    ld a, 160
    ld [wScrollTotal], a
    jr .started
.vertical:
    ld a, [wNewRow]             ; 16 rows down or up is the same, mod 32
    add a, 16
    and 31
    ld [wNewRow], a
    ld a, 32
    ld [wJobCount], a
    ld a, 128
    ld [wScrollTotal], a
.started:
    call PrepJob
    call ScrollRegisters
    call ScrollSprites
    scf
    ret

; One frame of scrolling (game logic, after VBlank).
ScrollTick:
    ld hl, wAnim
    inc [hl]
    ld a, [wJobCount]
    ld b, a
    ld a, [wJobIdx]
    cp b
    jr z, .advance
    ; hold still while any of the next three parts would scroll into view
    ; before it can be drawn (one part a frame)
    ld b, a
    ld a, [wScrollS]
    ld d, a
.look:
    ld a, d
    add a, SCROLL_STEP
    ld d, a
    push bc
    push de
    ld a, b
    call JobInfo
    pop de
    pop bc
    ld a, [wJobDl]
    cp d
    jr c, .hold
    inc b
    ld a, [wJobCount]
    cp b
    jr z, .advance
    ld a, [wScrollS]
    add a, SCROLL_STEP * 3
    cp d
    jr nz, .look
.advance:
    ld a, [wScrollTotal]
    ld b, a
    ld a, [wScrollS]
    add a, SCROLL_STEP
    cp b
    jr c, .set
    ld a, b
.set:
    ld [wScrollS], a
.hold:
    ld a, [wScrollTotal]
    ld b, a
    ld a, [wScrollS]
    cp b
    jr nz, .moving
    ld a, [wJobCount]
    ld b, a
    ld a, [wJobIdx]
    cp b
    jr z, FinishScroll
.moving:
    call PrepJob
    call ScrollRegisters
    jp ScrollSprites

FinishScroll:
    ld a, [wNewRow]
    ld [wOrgRow], a
    ld a, [wNewCol]
    ld [wOrgCol], a
    xor a
    ld [wScrollDir], a
    call ScrollRegisters
    call StartCritters
    call UpdateSprites
    jp SaveGame

; wSCX/wSCY for the origin and the scroll so far (written in VBlank).
ScrollRegisters:
    ld a, [wOrgCol]
    add a, a
    add a, a
    add a, a
    ld b, a
    ld a, [wOrgRow]
    add a, a
    add a, a
    add a, a
    ld c, a
    ld a, [wScrollS]
    ld d, a
    ld a, [wScrollDir]
    cp SCROLL_RIGHT
    jr nz, .notright
    ld a, b
    add a, d
    ld b, a
.notright:
    ld a, [wScrollDir]
    cp SCROLL_LEFT
    jr nz, .notleft
    ld a, b
    sub d
    ld b, a
.notleft:
    ld a, [wScrollDir]
    cp SCROLL_DOWN
    jr nz, .notdown
    ld a, c
    add a, d
    ld c, a
.notdown:
    ld a, [wScrollDir]
    cp SCROLL_UP
    jr nz, .notup
    ld a, c
    sub d
    ld c, a
.notup:
    ld a, b
    ld [wSCX], a
    ld a, c
    ld [wSCY], a
    ret

; While scrolling: only the bunny, carried along by the world until it
; reaches its place on the new screen.
ScrollSprites:
    ld hl, ShadowOAM + 8
    ld b, 36                    ; carrots, critters, icons, puff, shots, balloon, stars, burrow
    xor a
.hide:
    ld [hl+], a
    inc hl
    inc hl
    inc hl
    dec b
    jr nz, .hide
    ld a, [wScrollS]
    ld d, a
    ld a, [wPlayerX]
    ld b, a
    ld a, [wPlayerY]
    ld c, a
    ld a, [wScrollDir]
    cp SCROLL_RIGHT
    jr nz, .l
    ld a, EDGE_RIGHT            ; x = max(0, 144 - s)
    sub d
    jr nc, .x
    xor a
.x:
    ld b, a
    jr .draw
.l:
    cp SCROLL_LEFT
    jr nz, .d
    ld a, d                     ; x = min(144, s)
    cp EDGE_RIGHT
    jr c, .x
    ld a, EDGE_RIGHT
    jr .x
.d:
    cp SCROLL_DOWN
    jr nz, .u
    ld a, EDGE_DOWN             ; y = max(0, 112 - s)
    sub d
    jr nc, .y
    xor a
.y:
    ld c, a
    jr .draw
.u:
    ld a, d                     ; y = min(112, s)
    cp EDGE_DOWN
    jr c, .y
    ld a, EDGE_DOWN
    jr .y
.draw:
    jp DrawBunny

; ---------------------------------------------------------------- borders
; An edge that leads into another biome shows that biome's ground along it
; (one block deep), so the player can see the change coming. Biomes come in
; 4x4-screen patches, so at most one of left/right and one of up/down differ:
; slot A (FRINGE_TILES, BG palette 6) is for left/right, slot B
; (FRINGE_TILES + 4, palette 7) for up/down. Only the drawing changes
; (wDrawCells); wCells and walking stay as they were.

; wNeedA/wSideA, wNeedB/wSideB for the current screen. Keeps the RNG.
FringeNeeds:
    ld a, [wRngHi]
    push af
    ld a, [wRngLo]
    push af
    xor a
    ld [wNeedA], a
    ld [wNeedB], a
    ld [wSideA], a
    ld [wSideB], a
    ld a, [wRegionX]            ; left
    dec a
    ld b, a
    ld a, [wRegionY]
    ld c, a
    call .other
    jr z, .right
    ld [wNeedA], a
    jr .up
.right:
    ld a, [wRegionX]
    inc a
    ld b, a
    ld a, [wRegionY]
    ld c, a
    call .other
    jr z, .up
    ld [wNeedA], a
    ld a, 1
    ld [wSideA], a
.up:
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    dec a
    ld c, a
    call .other
    jr z, .down
    ld [wNeedB], a
    jr .kept
.down:
    ld a, [wRegionX]
    ld b, a
    ld a, [wRegionY]
    inc a
    ld c, a
    call .other
    jr z, .kept
    ld [wNeedB], a
    ld a, 1
    ld [wSideB], a
.kept:
    pop af
    ld [wRngLo], a
    pop af
    ld [wRngHi], a
    ret
; Z if screen (B, C) is this biome, else A = its biome + 1 (NZ).
.other:
    call BiomeAt
    ld b, a
    ld a, [wBiome]
    cp b
    ret z
    ld a, b
    inc a
    ret

; wDrawCells: wCells with the borders on top.
MakeDrawCells:
    ld hl, wDrawCells
    ld de, wCells
    ld bc, 80
    call MemCopy
    ld a, [wIsHome]
    and a
    call nz, DrawGarden
    ld a, [wNeedB]
    and a
    jr z, .cols
    ld hl, wDrawCells
    ld a, [wSideB]
    and a
    jr z, .top
    ld hl, wDrawCells + 70
.top:
    ld b, 10
.row:
    ld a, [hl]                  ; a wall of the world maze stays
    cp 2
    jr nc, .rowwall
    ld [hl], 5
.rowwall:
    inc hl
    dec b
    jr nz, .row
.cols:
    ld a, [wNeedA]
    and a
    ret z
    ld hl, wDrawCells
    ld a, [wSideA]
    and a
    jr z, .left
    ld hl, wDrawCells + 9
.left:
    ld de, 10
    ld b, 8
.col:
    ld a, [hl]
    cp 2
    jr nc, .colwall
    ld [hl], 4
.colwall:
    add hl, de
    dec b
    jr nz, .col
    ret

; Carry if a new border A and an old one B in the same slot are both there
; and are different biomes.
SlotClash:
    and a
    ret z
    ld c, a
    ld a, b
    and a
    ret z
    cp c
    ret z
    scf
    ret

; Both slots for the current screen, at once (LCD off).
LoadFringes:
    xor a
    ld [wLoadA], a
    ld [wLoadB], a
    ld a, [wNeedA]
    ld [wSlotA], a
    and a
    jr z, .b
    dec a
    ld b, 0
    call LoadSlot
.b:
    ld a, [wNeedB]
    ld [wSlotB], a
    and a
    ret z
    dec a
    ld b, 1
LoadSlot:                       ; A = biome, B = slot
    ld c, 3
.part:
    dec c
    push af
    push bc
    call LoadSlotPart
    pop bc
    pop af
    inc c
    dec c
    jr nz, .part
    ret

; Biome A's ground into slot B: C = 0 or 1 is half of its 4 tiles (32 bytes),
; C = 2 its colours. Short enough for VBlank.
LoadSlotPart:
    ld e, a
    ld a, c
    cp 2
    jr z, .pal
    swap a
    add a, a                    ; part * 32
    ld l, a
    ld h, e                     ; biome * 256: the ground is its first 4 tiles
    push bc
    ld de, BiomeTiles
    add hl, de
    ld d, h
    ld e, l
    pop bc
    ld a, b
    swap a
    add a, a
    add a, a                    ; slot * 64
    ld l, a
    ld a, c
    swap a
    add a, a
    add a, l
    ld l, a
    ld h, HIGH($8000 + FRINGE_TILES * 16)
    ld b, 32
.copy:
    ld a, [de]
    ld [hl+], a
    inc de
    dec b
    jr nz, .copy
    ret
.pal:
    ld a, e                     ; the ground's palette, in the light of the hour
    call GroundPal
    ld a, b
    add a, 6
    add a, a
    add a, a
    add a, a
    or $80
    ldh [rBCPS], a
    ld b, 8
.pals:
    ld a, [hl+]
    ldh [rBCPD], a
    dec b
    jr nz, .pals
    ret

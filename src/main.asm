; main.asm - Bunny Quest: start-up, the main loop and shared helpers.
;
; Build with:  python3 tools/build.py
; Everything else is pulled in with INCLUDE at the end of this file.

INCLUDE "hardware.inc"
INCLUDE "ram.asm"

SECTION "VBlank interrupt", ROM0[$0040]
    push af
    ld a, 1
    ldh [hVBlank], a
    pop af
    reti

SECTION "Entry", ROM0[$0100]
    nop
    jp Start
    ; $0104-$014F: the cartridge header, written by tools/build.py

SECTION "Main", ROM0[$0150]
Start:
    di
    ld sp, $E000
    ld b, a                     ; A is $11 on a Game Boy Color

    ; LCD off (it must be in VBlank to switch off)
.waitvb:
    ldh a, [rLY]
    cp 144
    jr c, .waitvb
    xor a
    ldh [rLCDC], a

    ; clear work RAM $C000-$CFFF
    ld hl, $C000
    ld de, $1000
.clear:
    xor a
    ld [hl+], a
    dec de
    ld a, d
    or e
    jr nz, .clear
    ld a, b
    ld [wIsCGB], a

    ; the sprite DMA routine has to run from high RAM
    ld hl, $FF80
    ld de, DmaRoutine
    ld b, DmaRoutineEnd - DmaRoutine
.dma:
    ld a, [de]
    ld [hl+], a
    inc de
    dec b
    jr nz, .dma

    ; tiles into VRAM, both maps cleared in both banks
    ld hl, $8000
    ld de, TileData
    ld bc, 4096
    call MemCopy
    ld a, 1
    ldh [rVBK], a
    ld hl, $9800
    ld bc, $0800
    xor a
    call MemFill
    xor a
    ldh [rVBK], a
    ld hl, $9800
    ld bc, $0800
    xor a
    call MemFill

    call InitPalettes
    call SoundInit
    ld a, $FF
    ld [wMusBiome], a
    xor a
    ldh [rSCX], a
    ldh [rSCY], a
    ld a, 7
    ldh [rWX], a
    ld a, 128
    ldh [rWY], a

    ld a, $FF                   ; a button already down (Start, after "pass the
    ld [wJoyHeld], a            ; game") doesn't count until it is let go
    call $FF80                  ; empty sprite table
    call TitleEnter

    xor a
    ldh [rIF], a
    ld a, 1                     ; VBlank interrupt only
    ldh [rIE], a
    ei

MainLoop:
    call WaitVBlank
    call $FF80                  ; sprites to the screen
    call VBlankWork
    call ReadJoypad
    call MusicTick
    call SfxTick
    ld hl, wFrame
    inc [hl]
    ld a, [wGameState]
    cp STATE_PLAY
    jr z, .play
    cp STATE_MAP
    jr z, .map
    cp STATE_TREE
    jr z, .tree
    cp STATE_ALBUM
    jr z, .album
    call TitleUpdate
    jr EndFrame
.album:
    call AlbumUpdate
    jr EndFrame
.tree:
    call TreeUpdate
    jr EndFrame
.map:
    call MapUpdate
    jr EndFrame
.play:
    call PlayUpdate
    jr EndFrame
EndFrame:
    call DrawCrown
    jr MainLoop

; Screen writes that must happen in VBlank, done first thing in the frame.
VBlankWork:
    ld a, [wTreeRedraw]         ; the tree after a skill is learnt (screen off)
    and a
    jr z, .noredraw
    xor a
    ld [wTreeRedraw], a
    call LcdOff
    call TreeDraw
    ld a, LCDC_PLAY
    ldh [rLCDC], a
    jp PadReleases
.noredraw:
    ld a, [wSCX]
    ldh [rSCX], a
    ld a, [wSCY]
    ldh [rSCY], a
    ld a, [wScrollDir]          ; the HUD waits while the screen scrolls
    and a
    jr nz, .seed
    ld a, [wShadeStep]
    and a
    call nz, ShadeStep
    ld a, [wHudDirty]
    and a
    jr z, .tree
    xor a
    ld [wHudDirty], a
    call DrawHudDigits
.tree:
    ld a, [wTreeDirty]
    and a
    jr z, .seed
    xor a
    ld [wTreeDirty], a
    call TreeText
.seed:
    ld a, [wTintDirty]
    and a
    jr z, .noTint
    xor a
    ld [wTintDirty], a
    call TitleTint
.noTint:
    ld a, [wFurDirty]
    and a
    call nz, BunnyFur
    ld a, [wSeedDirty]
    and a
    jp z, ScrollJob
    dec a                       ; two VBlanks: it doesn't all fit in one
    ld [wSeedDirty], a
    jr z, .second
    call DrawTitleSeed
    jp DrawTitleBest
.second:
    call DrawTitlePlayer
    jp DrawTitleLevel

WaitVBlank:
    halt
    ldh a, [hVBlank]
    and a
    jr z, WaitVBlank
    xor a
    ldh [hVBlank], a
    ret

DmaRoutine:
    ld a, HIGH(ShadowOAM)
    ldh [rDMA], a
    ld a, 40
.wait:
    dec a
    jr nz, .wait
    ret
DmaRoutineEnd:

; Joypad into wJoyHeld / wJoyPressed (see PAD_* in hardware.inc).
ReadJoypad:
    call PadRaw
    ld a, [wJoyHeld]
    cpl
    and b
    ld [wJoyPressed], a
    ld a, b
    ld [wJoyHeld], a
    ret

; Note buttons let go of during long screen-off work, so a quick second press
; right after still counts (never adds a press: it only clears held buttons).
PadReleases:
    push bc
    call PadRaw
    ld a, [wJoyHeld]
    and b
    ld [wJoyHeld], a
    pop bc
    ret

; B = the buttons down now (d-pad in the high nibble).
PadRaw:
    ld a, $20                   ; d-pad
    ldh [rP1], a
    ldh a, [rP1]
    ldh a, [rP1]
    cpl
    and $0F
    swap a
    ld b, a
    ld a, $10                   ; buttons
    ldh [rP1], a
    ldh a, [rP1]
    ldh a, [rP1]
    ldh a, [rP1]
    ldh a, [rP1]
    cpl
    and $0F
    or b
    ld b, a
    ld a, $30
    ldh [rP1], a
    ret

; Copy BC bytes from DE to HL.
MemCopy:
    ld a, [de]
    ld [hl+], a
    inc de
    dec bc
    ld a, b
    or c
    jr nz, MemCopy
    ret

; Fill BC bytes at HL with A.
MemFill:
    ld d, a
.loop:
    ld a, d
    ld [hl+], a
    dec bc
    ld a, b
    or c
    jr nz, .loop
    ret

; A = A mod E (E > 0).
ModE:
    cp e
    ret c
    sub e
    jr ModE

INCLUDE "render.asm"
INCLUDE "world.asm"
INCLUDE "title.asm"
INCLUDE "play.asm"
INCLUDE "critter.asm"
INCLUDE "scroll.asm"
INCLUDE "map.asm"
INCLUDE "album.asm"
INCLUDE "garden.asm"
INCLUDE "light.asm"
INCLUDE "party.asm"
INCLUDE "combat.asm"
INCLUDE "tree.asm"
INCLUDE "sound.asm"
INCLUDE "save.asm"
INCLUDE "gen/data.inc"

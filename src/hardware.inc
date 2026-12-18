; hardware.inc - Game Boy and Game Boy Color registers used by the game.

DEF rP1    EQU $FF00   ; joypad
DEF rDIV   EQU $FF04
DEF rIF    EQU $FF0F
DEF rNR10  EQU $FF10   ; sound channel 1 (sound effects)
DEF rNR11  EQU $FF11
DEF rNR12  EQU $FF12
DEF rNR13  EQU $FF13
DEF rNR14  EQU $FF14
DEF rNR21  EQU $FF16   ; sound channel 2 (melody)
DEF rNR22  EQU $FF17
DEF rNR23  EQU $FF18
DEF rNR24  EQU $FF19
DEF rNR30  EQU $FF1A   ; sound channel 3 (wave: bass)
DEF rNR31  EQU $FF1B
DEF rNR32  EQU $FF1C
DEF rNR33  EQU $FF1D
DEF rNR34  EQU $FF1E
DEF rNR50  EQU $FF24
DEF rNR51  EQU $FF25
DEF rNR52  EQU $FF26
DEF WAVE_RAM EQU $FF30
DEF rLCDC  EQU $FF40
DEF rSTAT  EQU $FF41
DEF rSCY   EQU $FF42
DEF rSCX   EQU $FF43
DEF rLY    EQU $FF44
DEF rDMA   EQU $FF46
DEF rBGP   EQU $FF47
DEF rOBP0  EQU $FF48
DEF rOBP1  EQU $FF49
DEF rWY    EQU $FF4A
DEF rWX    EQU $FF4B
DEF rVBK   EQU $FF4F   ; CGB: VRAM bank (1 = tile attributes)
DEF rBCPS  EQU $FF68   ; CGB: background palette index
DEF rBCPD  EQU $FF69
DEF rOCPS  EQU $FF6A   ; CGB: sprite palette index
DEF rOCPD  EQU $FF6B
DEF rIE    EQU $FFFF

DEF MAP0   EQU $9800   ; play field / title
DEF MAP1   EQU $9C00   ; window: the HUD
DEF SRAM_ENABLE EQU $0000

; LCDC settings. Both use tiles at $8000 and 8x16 sprites.
DEF LCDC_TITLE EQU %10010111   ; no window
DEF LCDC_PLAY  EQU %11110111   ; window (HUD) from $9C00

; Joypad bits after ReadJoypad.
DEF PAD_A      EQU %00000001
DEF PAD_B      EQU %00000010
DEF PAD_SELECT EQU %00000100
DEF PAD_START  EQU %00001000
DEF PAD_RIGHT  EQU %00010000
DEF PAD_LEFT   EQU %00100000
DEF PAD_UP     EQU %01000000
DEF PAD_DOWN   EQU %10000000

DEF rNR41 EQU $FF20             ; noise channel: length
DEF rNR42 EQU $FF21             ;   envelope
DEF rNR43 EQU $FF22             ;   frequency
DEF rNR44 EQU $FF23             ;   trigger

; console: a game computer built from logic parts. Edit, save, then Stop and Run.
; Byte 1 of each instruction is the opcode (stored from 256), byte 2 the argument (from 0).
.lanes 256 0

; The opcode is one bit per job. Several bits in one opcode all happen together.
;   bit 0 ADDX   X = X + argument     bit 4  only if RIGHT is held
;   bit 1 ADDY   Y = Y + argument     bit 5  only if LEFT is held
;   bit 2 PLOT   pixel at X,Y, colour = argument (0 light .. 3 dark)
;   bit 3 JUMP   go to the argument   bit 6  only if DOWN is held
;                                     bit 7  only if UP is held
; With none of bits 4-7 set an instruction always runs. X and Y wrap at 64, like the screen.
.op ADDX  00000001 nnnnnnnn
.op ADDY  00000010 nnnnnnnn
.op PLOT  00000100 000000cc
.op JUMP  00001000 nnnnnnnn

; shortcuts for this game: STEP moves one pixel, BACK undoes it, ERASE rubs out the pixel under the dot.
; The _R, _L, _D, _U on the end means the instruction only runs while that button is held.
.op DRAW    00000100 00000011
.op STEP_R  00010001 00000001
.op BACK_R  00010001 11111111
.op ERASE_R 00010100 00000000
.op STEP_L  00100001 11111111
.op BACK_L  00100001 00000001
.op ERASE_L 00100100 00000000
.op STEP_D  01000010 00000001
.op BACK_D  01000010 11111111
.op ERASE_D 01000100 00000000
.op STEP_U  10000010 11111111
.op BACK_U  10000010 00000001
.op ERASE_U 10000100 00000000

        ADDX 32          ; start in the middle
        ADDY 32
        DRAW

; For each button: step, draw the new dot, step back, rub out the old dot, step again.
; The new dot is drawn before the old one goes, so the dot never blinks.
loop:   STEP_R
        DRAW
        BACK_R
        ERASE_R
        STEP_R
        STEP_L
        DRAW
        BACK_L
        ERASE_L
        STEP_L
        STEP_D
        DRAW
        BACK_D
        ERASE_D
        STEP_D
        STEP_U
        DRAW
        BACK_U
        ERASE_U
        STEP_U
        JUMP loop

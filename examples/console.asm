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
;
; PLOT draws at the place X,Y has NOW, then the adds happen. So PUTX 1 means: draw here, then step
; right. The one argument is both the step and the colour (its low two bits), which is why the
; steps in this program are 1 (colour 1), 2 or -2 (colour 2), -1 or 3 (colour 3) and 4 (colour 0).
; Numbers cannot be negative here: 255 is -1, 254 is -2, 253 is -3 and so on.
.op ADDX    00000001 nnnnnnnn
.op ADDY    00000010 nnnnnnnn
.op PUT     00000100 000000cc
.op JUMP    00001000 nnnnnnnn
.op PUTX    00000101 nnnnnnnn
.op PUTY    00000110 nnnnnnnn
.op ADDXY   00000011 nnnnnnnn
.op PUTD    00000111 nnnnnnnn

.op MOVX_R  00010001 nnnnnnnn
.op MOVY_R  00010010 nnnnnnnn
.op MOVD_R  00010011 nnnnnnnn
.op PUT_R   00010100 000000cc
.op PUTX_R  00010101 nnnnnnnn
.op PUTY_R  00010110 nnnnnnnn
.op PUTD_R  00010111 nnnnnnnn

.op MOVX_L  00100001 nnnnnnnn
.op MOVY_L  00100010 nnnnnnnn
.op MOVD_L  00100011 nnnnnnnn
.op PUT_L   00100100 000000cc
.op PUTX_L  00100101 nnnnnnnn
.op PUTY_L  00100110 nnnnnnnn
.op PUTD_L  00100111 nnnnnnnn

.op MOVX_D  01000001 nnnnnnnn
.op MOVY_D  01000010 nnnnnnnn
.op MOVD_D  01000011 nnnnnnnn
.op PUT_D   01000100 000000cc
.op PUTX_D  01000101 nnnnnnnn
.op PUTY_D  01000110 nnnnnnnn
.op PUTD_D  01000111 nnnnnnnn

.op MOVX_U  10000001 nnnnnnnn
.op MOVY_U  10000010 nnnnnnnn
.op MOVD_U  10000011 nnnnnnnn
.op PUT_U   10000100 000000cc
.op PUTX_U  10000101 nnnnnnnn
.op PUTY_U  10000110 nnnnnnnn
.op PUTD_U  10000111 nnnnnnnn


; ---- start: corner marks, then the player in the middle ----
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        ADDX      250
        ADDY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        ADDX      58
        ADDY      250
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        ADDX      255
        ADDY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        ADDX      193
        ADDY      52
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        ADDX      1
        ADDY      255
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        ADDX      52
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        PUTX      1
        ADDX      255
        ADDY      251
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        PUTY      1
        ADDXY     225
        PUTX      255
        PUTX      2
        PUT       2
        ADDXY     255
        PUTY      2
        PUT       2
        ADDY      255

; ---- the game: one block per button. Each block turns the player one step, in 13 or 14 steps:
; draw the new dark centre, the new grey arms and the grey old centre, then rub out the 3 pixels
; the player has left. The dark centre always goes up before the old one turns grey, so the
; player never flickers. ----
loop:
        ; right
        MOVX_R    1
        PUTY_R    255
        PUTY_R    2
        PUT_R     2
        MOVD_R    255
        PUTX_R    2
        PUT_R     2
        MOVX_R    253
        PUT_R     0
        MOVD_R    1
        PUT_R     0
        MOVY_R    254
        PUT_R     0
        MOVD_R    1
        ; left
        MOVX_L    255
        PUTX_L    255
        PUTX_L    2
        PUT_L     2
        MOVD_L    255
        PUTY_L    2
        PUT_L     2
        MOVX_L    1
        PUT_L     0
        MOVY_L    254
        PUT_L     0
        MOVD_L    1
        PUT_L     0
        MOVX_L    254
        ; down
        MOVY_D    1
        PUTX_D    255
        PUTX_D    2
        PUT_D     2
        MOVD_D    255
        PUTY_D    2
        PUT_D     2
        MOVY_D    253
        PUT_D     0
        MOVD_D    1
        PUT_D     0
        MOVX_D    254
        PUT_D     0
        MOVD_D    1
        ; up
        MOVY_U    255
        PUTY_U    255
        PUTY_U    2
        PUT_U     2
        MOVD_U    255
        PUTX_U    2
        PUT_U     2
        MOVY_U    1
        PUT_U     0
        MOVX_U    254
        PUT_U     0
        MOVD_U    1
        PUT_U     0
        MOVY_U    254
        JUMP      loop

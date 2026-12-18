; console3: level 3, chase. Built from console by gamecpu3.
; Edit, save, then Stop and Run.  Each instruction is 4 bytes: ext, opcode, argument, condition (see the .lanes line).
.lanes 24576 0 8192 16384

;   opcode   bit 0 ADDX   X = X + argument            bit 4 SETF  write a flag of the sprite (it has four, 0 to 3)
;            bit 1 ADDY   Y = Y + argument            bit 5 LD    X / Y = argument (the adder adds to 0)
;            bit 2 PLOT   pixel at X,Y, shade in ext  bit 6 LATCH copy the buttons (once per loop)
;            bit 3 JUMP   go to the argument          bit 7 SEL   choose sprite 0..3 (0 player, 1..3 mobs)
;   condition  one bit per test; none set = always, and ext bit 3 turns the test round:
;            _R _L _D _U  a button is held         _HIT  the sprite touches the player
;            _F  _NF      flag n is set / not set  _CR _CL _CD _CU  the player is right / left / below / above (level 3)
;            SETF0 / SETF1 write a flag; _EQX / _EQY only when X (or Y) + argument is 0 (so the limit is 64 - limit);
;            _FEQX / _FEQY the same, but only when a second flag is set too (the argument's top two bits say which).
;   PLOT draws at the place X,Y has NOW, then the adds happen. The shade is the first operand, the step the last.
;   Numbers cannot be negative here: 255 is -1, 254 is -2.   Sprites: 0 the player, 1 to 3 the mobs.

.op SEL        00000000 10000000 nnnnnnnn 00000000
.op LDXY       00000000 00100011 nnnnnnnn 00000000
.op PUTY       000000ss 00000110 nnnnnnnn 00000000
.op PUTXY      000000ss 00000111 nnnnnnnn 00000000
.op PUTX       000000ss 00000101 nnnnnnnn 00000000
.op LDX        00000000 00100001 nnnnnnnn 00000000
.op LDY        00000000 00100010 nnnnnnnn 00000000
.op SETF1      0ii00100 00010000 00000000 00000000
.op ADDXY      00000000 00000011 nnnnnnnn 00000000
.op JUMP       00000000 00001000 nnnnnnnn 00000000
.op LATCH      00000000 01000000 00000000 00000000
.op PUTY_R     000000ss 00000110 nnnnnnnn 00000001
.op PUTXY_R    000000ss 00000111 nnnnnnnn 00000001
.op PUTX_R     000000ss 00000101 nnnnnnnn 00000001
.op PUTY_L     000001ss 00000110 nnnnnnnn 00000001
.op PUTXY_L    000001ss 00000111 nnnnnnnn 00000001
.op PUTX_L     000001ss 00000101 nnnnnnnn 00000001
.op PUTY_D     000100ss 00000110 nnnnnnnn 00000001
.op PUTXY_D    000100ss 00000111 nnnnnnnn 00000001
.op PUTX_D     000100ss 00000101 nnnnnnnn 00000001
.op PUTX_U     000101ss 00000101 nnnnnnnn 00000001
.op PUTXY_U    000101ss 00000111 nnnnnnnn 00000001
.op PUTY_U     000101ss 00000110 nnnnnnnn 00000001
.op SETF1_FEQX 0ii00100 00010000 kknnnnnn 00010000
.op SETF0_FEQX 0ii00000 00010000 kknnnnnn 00010000
.op SETF1_FEQY 0ii10100 00010000 kknnnnnn 00010000
.op SETF0_FEQY 0ii10000 00010000 kknnnnnn 00010000
.op ADDX_F     0ii00000 00000001 nnnnnnnn 00000100
.op ADDY_F     0ii00000 00000010 nnnnnnnn 00000100
.op JUMP_HIT   00000000 00001000 nnnnnnnn 00000010
.op TOG        1ii00100 00010000 00000000 00000000
.op JUMP_NF    0ii01000 00001000 nnnnnnnn 00000100
.op ADDY_CD    00010000 00000010 nnnnnnnn 00100000
.op ADDY_CU    00010100 00000010 nnnnnnnn 00100000
.op ADDX_CR    00000000 00000001 nnnnnnnn 00100000
.op ADDX_CL    00000100 00000001 nnnnnnnn 00100000
.op SETF0_EQX  0ii00000 00010000 00nnnnnn 00001000
.op SETF1_EQX  0ii00100 00010000 00nnnnnn 00001000
.op SETF0_EQY  0ii10000 00010000 00nnnnnn 00001000
.op SETF1_EQY  0ii10100 00010000 00nnnnnn 00001000
.op ADDX_NF    0ii01000 00000001 nnnnnnnn 00000100
.op ADDY_NF    0ii01000 00000010 nnnnnnnn 00000100

; ---- start: place the player and the three mobs, draw them once, then run the loop ----
start:
        SEL        0    ; sprite 0 is the player; every instruction after SEL works on that sprite
        LDXY       32    ; X = Y = 32
        PUTY       3, 255    ; draw the diamond
        PUTXY      2, 1
        PUTX       2, 254
        PUTXY      2, 1
        PUTY       2, 255

        SEL        1    ; mob 1: walks round a box along the top, clockwise
        LDX        6
        LDY        4
        SETF1      0    ; it starts moving +x
        ADDXY      255    ; draw the ring
        PUTX       2, 1
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1

        SEL        2    ; mob 2: chases you, one step along one axis at a time, every other frame
        LDX        56
        LDY        56
        ADDXY      255    ; draw the ring
        PUTX       2, 1
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1

        SEL        3    ; mob 3: bounces diagonally
        LDX        10
        LDY        50
        SETF1      0    ; moving towards larger x
        ADDXY      255    ; draw the ring
        PUTX       2, 1
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1
        JUMP       loop    ; skip the hit routine

; ---- the player was hit: rub it out, put it back at the start, draw it ----
hit:
        SEL        0
        PUTY       0, 255    ; rub out the diamond
        PUTXY      0, 1
        PUTX       0, 254
        PUTXY      0, 1
        PUTY       0, 255
        LDXY       32
        PUTY       3, 255    ; draw it at the start
        PUTXY      2, 1
        PUTX       2, 254
        PUTXY      2, 1
        PUTY       2, 255

        SEL        2    ; and the chaser starts again too
        ADDXY      255    ; rub out its ring
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDXY      1
        LDX        56
        LDY        56
        ADDXY      255    ; draw it at its start
        PUTX       2, 1
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1
        JUMP       loop

; ---- the loop: buttons, then the player, then each mob ----
loop:
        LATCH          ; copy the four buttons: every instruction below sees the same ones
        SEL        0

        PUTY_R     2, 255    ; player right
        PUTY_R     0, 2
        PUTXY_R    0, 255
        PUTX_R     0, 2
        PUTX_R     3, 1
        PUTXY_R    2, 255
        PUTY_R     2, 2
        PUTY_R     2, 255

        PUTY_L     2, 255    ; player left
        PUTXY_L    0, 1
        PUTX_L     0, 253
        PUTX_L     2, 1
        PUTXY_L    3, 1
        PUTX_L     0, 255
        PUTY_L     2, 254
        PUTY_L     2, 1

        PUTY_D     2, 255    ; player down
        PUTXY_D    0, 1
        PUTX_D     0, 254
        PUTXY_D    0, 1
        PUTX_D     3, 1
        PUTX_D     2, 254
        PUTXY_D    2, 1
        PUTY_D     2, 255

        PUTX_U     2, 1    ; player up
        PUTX_U     0, 254
        PUTXY_U    0, 1
        PUTY_U     0, 254
        PUTY_U     3, 255
        PUTXY_U    2, 1
        PUTX_U     2, 254
        PUTX_U     2, 1

        SEL        1    ; mob 1: walks round a box along the top, clockwise
        SETF1_FEQX 1, 0, 8    ; at x = 56 while in state 0: go to state 1
        SETF0_FEQX 0, 0, 8
        SETF1_FEQY 2, 1, 52
        SETF0_FEQY 1, 1, 52
        SETF1_FEQX 3, 2, 58
        SETF0_FEQX 2, 2, 58
        SETF1_FEQY 0, 3, 60
        SETF0_FEQY 3, 3, 60
        ADDXY      255    ; rub out the ring
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDX_F     0, 1    ; step: only the one that matches the mob's state runs
        ADDY_F     1, 1
        ADDX_F     2, 255
        ADDY_F     3, 255
        PUTX       2, 1    ; draw the ring
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        2    ; mob 2: chases you, one step along one axis at a time, every other frame
        TOG        0    ; flag 0 flips every frame ...
        JUMP_NF    0, skip2    ; ... and the chaser only moves when it is set
        ADDXY      255    ; rub out the ring
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDXY      1
        ADDY_CD    1    ; player below and lined up in x: down
        ADDY_CU    255
        ADDX_CR    1    ; player to the right: right
        ADDX_CL    255
        ADDXY      255    ; draw the ring
        PUTX       2, 1
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1
skip2:
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        3    ; mob 3: bounces diagonally
        SETF0_EQX  0, 20    ; turn at the ends of the box
        SETF1_EQX  0, 60
        SETF0_EQY  1, 6
        SETF1_EQY  1, 46
        ADDXY      255    ; rub out the ring
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDX_F     0, 1
        ADDX_NF    0, 255
        ADDY_F     1, 1
        ADDY_NF    1, 255
        PUTX       2, 1    ; draw the ring
        PUTX       2, 1
        PUTY       2, 1
        PUTY       2, 1
        PUTX       2, 255
        PUTX       2, 255
        PUTY       2, 255
        PUTY       2, 255
        ADDXY      1
        JUMP_HIT   hit    ; touching the player? then start over
        JUMP       loop

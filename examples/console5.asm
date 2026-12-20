; console5: level 5, four chasers and a table of the ten longest runs. Built from console by gamecpu5.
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

;   level 4 adds   _NR / _FR  the player is near (within 8 on both axes) / far     _RR _RL _RD _RU  this frame's random direction is right / left / down / up
;            _YR _YL _YD _YU  the chase, but the Y gap is closed first (the plain _CR _CL _CD _CU close X first)
;            SEL chooses sprite 0..4 (0 the player, 1..4 the chasers); player flag 0 restarts the frame counter (SETF1 0 in the hit routine)

.op JUMP       00000000 00001000 nnnnnnnn 00000000
.op LATCH      00000000 01000000 00000000 00000000
.op SEL        00000000 10000000 nnnnnnnn 00000000
.op SETF0      0ii00000 00010000 00000000 00000000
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
.op TOG        1ii00100 00010000 00000000 00000000
.op JUMP_NF    0ii01000 00001000 nnnnnnnn 00000100
.op ADDXY      00000000 00000011 nnnnnnnn 00000000
.op PUTX       000000ss 00000101 nnnnnnnn 00000000
.op PUTY       000000ss 00000110 nnnnnnnn 00000000
.op ADDY_CD    00010000 00000010 nnnnnnnn 00100000
.op ADDY_CU    00010100 00000010 nnnnnnnn 00100000
.op ADDX_CR    00000000 00000001 nnnnnnnn 00100000
.op ADDX_CL    00000100 00000001 nnnnnnnn 00100000
.op JUMP_HIT   00000000 00001000 nnnnnnnn 00000010
.op ADDX_YR    00100000 00000001 nnnnnnnn 00100000
.op ADDX_YL    00100100 00000001 nnnnnnnn 00100000
.op ADDY_YD    00110000 00000010 nnnnnnnn 00100000
.op ADDY_YU    00110100 00000010 nnnnnnnn 00100000
.op JUMP_NR    00000000 00001000 nnnnnnnn 01000000
.op ADDX_RR    00000000 00000001 nnnnnnnn 10000000
.op ADDX_RL    00000100 00000001 nnnnnnnn 10000000
.op ADDY_RD    00010000 00000010 nnnnnnnn 10000000
.op ADDY_RU    00010100 00000010 nnnnnnnn 10000000
.op JUMP_FR    00001000 00001000 nnnnnnnn 01000000
.op SETF1      0ii00100 00010000 00000000 00000000
.op PUTXY      000000ss 00000111 nnnnnnnn 00000000
.op LDXY       00000000 00100011 nnnnnnnn 00000000
.op LDX        00000000 00100001 nnnnnnnn 00000000
.op LDY        00000000 00100010 nnnnnnnn 00000000

; ---- start: the hit routine also draws everything for the first time (the screen starts blank, so rubbing out first does no harm) ----
start:
        JUMP       hit

; ---- the loop: buttons, then the player, then each chaser ----
loop:
        LATCH          ; copy the four buttons (and count one frame, and step the random bits): every instruction below sees the same ones
        SEL        0
        SETF0      0    ; player flag 0 is the frame counter's reset: it was set by the hit routine and has just reset the counter
        SETF0      1    ; player flag 1 starts the score table: the hit routine set it, the table is done long before this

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

        SEL        1    ; mob 1: Blinky chases you along x first, every other frame
        TOG        0    ; flag 0 flips every frame ...
        JUMP_NF    0, skip1    ; ... and it only moves when the flag is set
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
        PUTX       3, 1
        PUTX       3, 1
        PUTY       3, 1
        PUTY       3, 1
        PUTX       3, 255
        PUTX       3, 255
        PUTY       3, 255
        PUTY       3, 255
        ADDXY      1
skip1:
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        2    ; mob 2: Pinky chases you along y first, every other frame
        TOG        0    ; flag 0 flips every frame ...
        JUMP_NF    0, skip2    ; ... and it only moves when the flag is set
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
        ADDX_YR    1    ; player to the right and lined up in y: right
        ADDX_YL    255
        ADDY_YD    1    ; player below: down
        ADDY_YU    255
        ADDXY      255    ; draw the ring
        PUTX       3, 1
        PUTX       3, 1
        PUTY       3, 1
        PUTY       3, 1
        PUTX       3, 255
        PUTX       3, 255
        PUTY       3, 255
        PUTY       3, 255
        ADDXY      1
skip2:
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        3    ; mob 3: Clyde chases you while you are far and wanders when you are near
        TOG        0    ; flag 0 flips every frame ...
        JUMP_NF    0, skip3    ; ... and it only moves when the flag is set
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
        JUMP_NR    wander3    ; the player is near: wander instead
        ADDY_CD    1    ; player below and lined up in x: down
        ADDY_CU    255
        ADDX_CR    1    ; player to the right: right
        ADDX_CL    255
        JUMP       draw3
wander3:
        ADDX_RR    1    ; one of these four runs: the two random bits say which
        ADDX_RL    255
        ADDY_RD    1
        ADDY_RU    255
        ADDX_RR    1
        ADDX_RL    255
        ADDY_RD    1
        ADDY_RU    255
draw3:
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
skip3:
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        4    ; mob 4: Guard wanders until you come near, then chases you
        TOG        0    ; flag 0 flips every frame ...
        JUMP_NF    0, skip4    ; ... and it only moves when the flag is set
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
        JUMP_FR    wander4    ; the player is far: wander instead
        ADDX_YR    1    ; player to the right and lined up in y: right
        ADDX_YL    255
        ADDY_YD    1    ; player below: down
        ADDY_YU    255
        JUMP       draw4
wander4:
        ADDX_RR    1    ; one of these four runs: the two random bits say which
        ADDX_RL    255
        ADDY_RD    1
        ADDY_RU    255
        ADDX_RR    1
        ADDX_RL    255
        ADDY_RD    1
        ADDY_RU    255
draw4:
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
skip4:
        JUMP_HIT   hit    ; touching the player? then start over
        JUMP       loop

; ---- the player was hit (and the first time through): rub everything out, put everyone at their start, draw, restart the frame counter ----
hit:
        SEL        0
        SETF1      0    ; player flag 0 resets the frame counter on the next LATCH
        SETF1      1    ; player flag 1 puts the counter's value into the score table (it takes about 25 clocks, the counter keeps its value until the LATCH)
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

        SEL        1    ; Blinky starts again in its corner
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
        LDX        58
        LDY        6
        ADDXY      255    ; draw it at its start
        PUTX       3, 1
        PUTX       3, 1
        PUTY       3, 1
        PUTY       3, 1
        PUTX       3, 255
        PUTX       3, 255
        PUTY       3, 255
        PUTY       3, 255
        ADDXY      1

        SEL        2    ; Pinky starts again in its corner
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
        LDX        6
        LDY        58
        ADDXY      255    ; draw it at its start
        PUTX       3, 1
        PUTX       3, 1
        PUTY       3, 1
        PUTY       3, 1
        PUTX       3, 255
        PUTX       3, 255
        PUTY       3, 255
        PUTY       3, 255
        ADDXY      1

        SEL        3    ; Clyde starts again in its corner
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
        LDX        58
        LDY        58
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

        SEL        4    ; Guard starts again in its corner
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
        LDX        6
        LDY        6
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

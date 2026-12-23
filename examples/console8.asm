; console8: level 8, console7 with sounds on a buzzer. Built from console by gamecpu8.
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
.op JUMP_F     0ii00000 00001000 nnnnnnnn 00000100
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
.op PUTXY      000000ss 00000111 nnnnnnnn 00000000
.op SETF1      0ii00100 00010000 00000000 00000000
.op JUMP_NF    0ii01000 00001000 nnnnnnnn 00000100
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

        SEL        6    ; mob 1: Blinky chases you along x first, every other frame. Sprite 6 has no registers: its flag 0 says "skip this frame" for Blinky and Pinky, flag 1 for Clyde and Guard
        JUMP_F     0, skip1    ; they move every other frame at first, then 3 of 4, then every frame (Blinky and Pinky after 15 and 30 s, Clyde and Guard after 30 and 60 s)
        SEL        1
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
        SEL        1    ; the hit test looks at the selected sprite
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        6    ; mob 2: Pinky chases you along y first, every other frame. Sprite 6 has no registers: its flag 0 says "skip this frame" for Blinky and Pinky, flag 1 for Clyde and Guard
        JUMP_F     0, skip2    ; they move every other frame at first, then 3 of 4, then every frame (Blinky and Pinky after 15 and 30 s, Clyde and Guard after 30 and 60 s)
        SEL        2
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
        SEL        2    ; the hit test looks at the selected sprite
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        6    ; mob 3: Clyde chases you while you are far and wanders when you are near. Sprite 6 has no registers: its flag 0 says "skip this frame" for Blinky and Pinky, flag 1 for Clyde and Guard
        JUMP_F     1, skip3    ; they move every other frame at first, then 3 of 4, then every frame (Blinky and Pinky after 15 and 30 s, Clyde and Guard after 30 and 60 s)
        SEL        3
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
        SEL        3    ; the hit test looks at the selected sprite
        JUMP_HIT   hit    ; touching the player? then start over

        SEL        6    ; mob 4: Guard wanders until you come near, then chases you. Sprite 6 has no registers: its flag 0 says "skip this frame" for Blinky and Pinky, flag 1 for Clyde and Guard
        JUMP_F     1, skip4    ; they move every other frame at first, then 3 of 4, then every frame (Blinky and Pinky after 15 and 30 s, Clyde and Guard after 30 and 60 s)
        SEL        4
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
        SEL        4    ; the hit test looks at the selected sprite
        JUMP_HIT   hit    ; touching the player? then start over
        JUMP       loop

; ---- the player was hit (and the first time through): rub everyone out, show the table, then put everyone at their start and go on ----
hit:
        SEL        0
        PUTY       0, 255    ; rub out the diamond
        PUTXY      0, 1
        PUTX       0, 254
        PUTXY      0, 1
        PUTY       0, 255
        SEL        1
        ADDXY      255    ; rub out ring 1
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDXY      1
        SEL        2
        ADDXY      255    ; rub out ring 2
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDXY      1
        SEL        3
        ADDXY      255    ; rub out ring 3
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDXY      1
        SEL        4
        ADDXY      255    ; rub out ring 4
        PUTX       0, 1
        PUTX       0, 1
        PUTY       0, 1
        PUTY       0, 1
        PUTX       0, 255
        PUTX       0, 255
        PUTY       0, 255
        PUTY       0, 255
        ADDXY      1
        SEL        0
        SETF1      1    ; player flag 1: put this run into the table (the time stops while the menu flag is set)
        SETF1      2    ; player flag 2: the menu: the screen shows the table until about 3 seconds have passed
        SEL        5    ; sprite 5 has no registers: its flags are signals: flag 0 = the menu time is up, flag 1 = the screen has been wiped
menuwait:
        JUMP_NF    0, menuwait
        SEL        0
        SETF0      2    ; menu off ...
        SETF1      3    ; ... and wipe: the chip blanks the table cells once
        SEL        5
wipewait:
        JUMP_NF    1, wipewait
        SEL        0
        SETF0      3
        SETF0      1
        LDXY       32
        PUTY       3, 255    ; draw the player at the start
        PUTXY      2, 1
        PUTX       2, 254
        PUTXY      2, 1
        PUTY       2, 255
        SEL        1    ; Blinky starts again in its corner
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
        SEL        0
        SETF1      0    ; player flag 0 restarts the time (it is cleared again at the top of the loop)
        JUMP       loop

; ---- data after the program (flat addresses): the cells of the text on the screen at 512 (4 bytes each: position, source), the font at 1024 and the sound patterns at 1280 (divisors) and 1344 (lengths) ----
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 6, 67, 0, 0, 7, 66, 0, 0, 8
.byte 65, 0, 0, 9, 1, 0, 0, 10, 64, 0, 0, 32, 0, 0, 0, 33
.byte 10, 0, 0, 35, 135, 0, 0, 36, 134, 0, 0, 37, 133, 0, 0, 38
.byte 1, 0, 0, 39, 132, 0, 0, 48, 0, 0, 0, 49, 9, 0, 0, 51
.byte 139, 0, 0, 52, 138, 0, 0, 53, 137, 0, 0, 54, 1, 0, 0, 55
.byte 136, 0, 0, 64, 0, 0, 0, 65, 8, 0, 0, 67, 143, 0, 0, 68
.byte 142, 0, 0, 69, 141, 0, 0, 70, 1, 0, 0, 71, 140, 0, 0, 80
.byte 0, 0, 0, 81, 15, 0, 0, 83, 147, 0, 0, 84, 146, 0, 0, 85
.byte 145, 0, 0, 86, 1, 0, 0, 87, 144, 0, 0, 96, 0, 0, 0, 97
.byte 14, 0, 0, 99, 151, 0, 0, 100, 150, 0, 0, 101, 149, 0, 0, 102
.byte 1, 0, 0, 103, 148, 0, 0, 40, 0, 0, 0, 41, 13, 0, 0, 43
.byte 155, 0, 0, 44, 154, 0, 0, 45, 153, 0, 0, 46, 1, 0, 0, 47
.byte 152, 0, 0, 56, 0, 0, 0, 57, 12, 0, 0, 59, 159, 0, 0, 60
.byte 158, 0, 0, 61, 157, 0, 0, 62, 1, 0, 0, 63, 156, 0, 0, 72
.byte 0, 0, 0, 73, 3, 0, 0, 75, 163, 0, 0, 76, 162, 0, 0, 77
.byte 161, 0, 0, 78, 1, 0, 0, 79, 160, 0, 0, 88, 0, 0, 0, 89
.byte 2, 0, 0, 91, 167, 0, 0, 92, 166, 0, 0, 93, 165, 0, 0, 94
.byte 1, 0, 0, 95, 164, 0, 0, 104, 10, 0, 0, 105, 11, 0, 0, 107
.byte 171, 0, 0, 108, 170, 0, 0, 109, 169, 0, 0, 110, 1, 0, 0, 111
.byte 168, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 7, 5, 5, 5, 7, 0, 0, 0, 2
.byte 3, 2, 2, 7, 0, 0, 0, 7, 4, 7, 1, 7, 0, 0, 0, 7
.byte 4, 7, 4, 7, 0, 0, 0, 5, 5, 7, 4, 4, 0, 0, 0, 7
.byte 1, 7, 4, 7, 0, 0, 0, 7, 1, 7, 5, 7, 0, 0, 0, 7
.byte 4, 4, 2, 2, 0, 0, 0, 7, 5, 7, 5, 7, 0, 0, 0, 7
.byte 5, 7, 4, 7, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 4, 3, 2, 1, 0, 0, 0, 0, 2
.byte 0, 1, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 7, 9, 0, 3
.byte 2, 1, 0, 1, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
.byte 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 3, 15, 15, 15, 15, 0
.byte 0, 2, 15, 15, 15, 15, 15, 1, 1, 1, 1, 1, 1, 3, 15, 1
.byte 1, 1, 0, 1, 0, 4, 15

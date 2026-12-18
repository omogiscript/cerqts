# console2: dodge (level 2)

The next step up from **console**. Same screen and the same four arrow keys, but the chip is a bigger clone of `gamecpu`
and the screen now has three small grey squares on patrol. Touch one and the player goes back to the middle.
Copy **console2** from the home screen, open it and press **Run**. No sketch or build step.
**console** is untouched: it is still the small chip, so you can open the two side by side and see what each new feature costs in parts.

The dark diamond in the middle is you. Hold the arrow keys to move it (it wraps round the edges). The three mobs:

| Mob | Moves | Patrols |
|-----|-------|---------|
| 1 | round a box, clockwise: right, down, left, up | the top, x 6 to 56, y 4 to 12 |
| 2 | round a tall box, anticlockwise | the right-hand side, x 52 to 60, y 20 to 58 |
| 3 | diagonally, like a screensaver | the box x 4 to 44, y 18 to 58 |

Mobs 1 and 2 use both directions but only one at a time, so they never move diagonally. The patrols never cross each other,
so only the player can touch a mob. "Touch" means the two 3x3 boxes overlap, so a corner can count even when no pixel overlaps.
To change the speed, select the clock and press Up or Down (it starts at 3000 Hz: a frame is about 125 instructions, so about 24 frames a second).

## What was added to the chip

| Part | Job |
|------|-----|
| **gamecpu2** | The processor, a chip in `chips/console2.gamecpu.chip` (the `gamecpu` tab of the console2 project). Select it and press Enter to look inside, or See through. |
| 16-bit counter | The program counter. The 8-bit one of `console` ran out at 256 instructions; this program has 189, and the ROM can hold 8192. |
| 4 ROM lanes | Every instruction is 4 bytes: ext, opcode, argument, condition. `console2.bin` keeps each lane in its own 8192-byte block. |
| 4 sprites | Sprite 0 is the player, 1 to 3 are the mobs. Each has its own X and Y register. One X adder and one Y adder serve all of them: `SEL` picks the sprite and a 4-way mux feeds the adders and the screen. |
| Hit detector | Subtracts the selected sprite from the player (two adders) and checks that both differences are within 2, counting round the 64 pixel edge. |
| Flags | Twelve flip-flops: four for each mob. A walker keeps "which way am I going" in them, one flag set at a time. |
| Compare with a constant | Is X (or Y) plus the argument equal to 0 (mod 64)? This is how a mob knows it is at a corner or at the end of its patrol. |
| Condition byte | One bit per test (a button, HIT, a flag, the compare, or a flag and the compare together). With none set an instruction always runs. A NOT bit in ext turns the test round. |

## The instructions

Each instruction is 4 bytes, one bit per job, and any mix of bits happens together. In `console2.asm` the `.op` lines list the bits in this order: **ext, opcode, argument, condition**.

| Byte | Bits |
|------|------|
| opcode | 0 ADDX, 1 ADDY, 2 PLOT, 3 JUMP, 4 SETF (write a flag), 5 LD (the adders add to 0, so X / Y = argument), 6 LATCH (copy the buttons), 7 SEL (choose the sprite) |
| argument | the step, the jump target (so 0 to 255), the compare constant, or the new sprite |
| condition | 0 a button (ext says which), 1 HIT, 2 FLAG, 3 EQ, 4 FEQ (a flag and EQ), 5 CHASE (level 3) |
| ext | 0 to 1 the shade, 2 the value for SETF (or the sign), 3 NOT, 4 axis (X or Y), 5 to 6 which flag, 7 toggle (level 3) |

As in `console`, PLOT draws at the place X,Y has *now* and then the adds happen. The shade is its own field (the first operand), so the step is free:
`PUTX 2, 1` means "shade 2 here, then step right". Numbers cannot be negative in the assembler: 255 is -1, 254 is -2.
The names say what they test: `_R _L _D _U` a button, `_F n` / `_NF n` flag n is set / not set, `_EQX` / `_EQY` the compare, `_FEQX` / `_FEQY` a flag and the compare, `_HIT`.

A hollow 3x3 mob is drawn by walking round it: one instruction per pixel, each one a plot and a step. A mob moves by rubbing out
its ring, stepping, and drawing the ring again.

## How a mob walks round its box

A walker has four flags: "moving +x", "+y", "-x", "-y". Exactly one is set. Its step is four instructions, `ADDX_F 0, 1` / `ADDY_F 1, 1` / `ADDX_F 2, 255` / `ADDY_F 3, 255`,
and only the one for the set flag runs, so it moves along one axis. At each corner there are two instructions:
`SETF1_FEQX 1, 0, 8` means "set flag 1 if flag 0 is set and X + 8 is 0 (X is 56)", and `SETF0_FEQX 0, 0, 8` clears flag 0. The "flag and compare" test is needed because
the mob is also at X = 56 all the way down the right side, and only the flag says it has just arrived.

## The program

`console2.asm` is built by `console-tools/program2.py` (run `python3 console-tools/gen2.py`), or edit the `.asm` by hand.

- `start` (0 to 49) places everything and draws it once.
- `hit` (50 to 62) rubs out the player, puts it back at 32,32 and draws it.
- `loop` (63 to 188) is the frame: `LATCH` the buttons, move the player (four blocks, one per button), then for each mob: turn, rub out, step, draw, and `JUMP_HIT hit`.

## Things to try

- Change a patrol: the start position after `SEL`, and the numbers in the corner instructions (the last one is 64 minus the limit).
- Make mob 3 walk a box too: copy the corner and step instructions of mob 1 and give it a start flag.
- Make a mob faster: step by 2 (`ADDX_F 0, 2`, `ADDX_F 2, 254`). The turn is an equality test, so the start position and the limits must all have the same parity or the mob steps over its limit and runs off the screen.
- Add a fourth mob. The chip has no more sprites, so this is the exercise: another register pair, a wider mux and four more flags.
- **console3** adds the chase.

## Limits

- A program can have at most 8192 instructions (13 bits of the counter reach the ROM), but a jump can only go to 0 to 255, because
  the target is the argument byte. Put the loop and the routines you jump to early.
- A corner can count as a hit when the 3x3 shapes miss by a pixel.
- Four sprites and three mobs: the instruction has two bits for the sprite number.

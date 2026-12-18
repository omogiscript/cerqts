# console: a game computer

A tiny console made of logic parts: a CPU you can open and read, a 64x64 screen and four arrow keys.
Copy **console** from the home screen, open it and press **Run**. No sketch or build step.
A small diamond (dark centre, grey arms) appears in the middle of the screen, with light marks in the four corners.
Hold the arrow keys to move it. It wraps round the edges.

To change the speed, select the clock and press Up or Down.

## The parts

| Part | Job |
|------|-----|
| **gamecpu** | The processor, a chip in `chips/console.gamecpu.chip`, the `gamecpu` tab of the console project (open the tab to edit it, press Make chip to save it). Select it and press Enter to look inside, or See through. |
| **Clock** | 1500 Hz. One instruction per tick. |
| **Right, Left, Down, Up** | Key parts, bound to the arrow keys. Click one with the mouse to press it. |
| **Screen 64** | Takes X, Y, a shade and a write pulse straight from the chip. |

## How the CPU works

Each instruction is two bytes. `console.bin` holds the opcodes from byte 256 and the arguments from byte 0,
so the program counter can read both at once.

The opcode has one bit per job, and any mix of bits happens together:

| Bit | Name | Effect |
|-----|------|--------|
| 0 | ADDX | X = X + argument |
| 1 | ADDY | Y = Y + argument |
| 2 | PLOT | draw a pixel at X, Y in the shade given by the argument (0 light, 3 dark) |
| 3 | JUMP | go to the argument |
| 4 to 7 | RIGHT, LEFT, DOWN, UP | run only while that button is held. With none set, the instruction always runs |

X and Y are 8 bits wide but the screen only looks at the low 6, so a dot that leaves one edge comes in at the other.

**The buttons are latched.** Four flip-flops copy the buttons each time a JUMP opcode is reached, once
per loop. Every instruction in a loop sees the same buttons. Without this, releasing a key halfway through
the five steps for one direction would leave a stray pixel behind.

## The program

`console.asm` names each instruction and holds the program. It is built by `console-tools/program.py`
(run `python3 console-tools/gen.py`), which picks the shortest order of pixels; you can also edit the
`.asm` by hand.

**PLOT draws first, then the adds happen.** An instruction with PLOT and ADDX draws at the place X,Y has now
and then steps. Its one argument is both the step and the shade (its low two bits), so a step of 1 draws shade 1,
2 or -2 shade 2, -1 or 3 shade 3, and 4 shade 0. The program uses this to draw and move in one instruction.
Numbers cannot be negative in the assembler: 255 is -1, 254 is -2, 253 is -3.

Start: four corner marks (shade 1, six pixels each way), then the player in the middle. Then for each button
one block of 13 or 14 instructions moves the player one pixel. For right it is:

    MOVX_R 1      go to the new centre
    PUTY_R 255    dark centre, then up one
    PUTY_R 2      grey arm, then down two
    PUT_R 2       grey arm
    ...           the grey tip, the grey old centre, then rub out the 3 pixels the player left (shade 0)

The new dark centre goes up before the old one turns grey, so there is always a dark pixel on the screen.
A loop is 53 instructions, so at 1500 Hz the player moves about 28 pixels a second.

The corner marks are drawn once. When the player runs over one, the pixels it touches are rubbed out and do not
come back. Delete the lines under `start` that draw them if you prefer a clean screen. Walls that stop the
player belong to the rules step.

Edit `projects/console.asm` in any text editor (or press Code), save, then Stop and Run.

## Things to try

- Delete the `PUT_R 0` lines in the right block: the player leaves a trail when it moves right.
- Change the shades: the centre is 3, the arms 2, the marks 1.
- Draw a bigger player: the blocks are plain instructions, so add pixels and the matching erases.
- Open `gamecpu` and add a fifth button. The opcode is full, so you would need to fold the four
  button bits into a 2-bit code. That is a good exercise.

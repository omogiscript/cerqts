# console: a game computer

A tiny console made of logic parts: a CPU you can open and read, a 64x64 screen and four arrow keys.
Copy **console** from the home screen, open it and press **Run**. No sketch or build step.
A dot appears in the middle of the screen. Hold the arrow keys to move it. It wraps round the edges.

To change the speed, select the clock and press Up or Down.

## The parts

| Part | Job |
|------|-----|
| **gamecpu** | The processor, a chip in `chips/console.gamecpu.chip`, the `gamecpu` tab of the console project (open the tab to edit it, press Make chip to save it). Select it and press Enter to look inside, or See through. |
| **Clock** | 600 Hz. One instruction per tick. |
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

`console.asm` names each instruction and holds the program. For each button it does five steps:

    STEP_R    move right (only if Right is held)
    DRAW      draw the dot in its new place
    BACK_R    step back
    ERASE_R   rub out the old dot
    STEP_R    step right again

The new dot goes up before the old one goes, so the dot never blinks. A loop is 21 instructions, so at 600 Hz
the dot moves about 28 pixels a second.

Edit `projects/console.asm` in any text editor (or press Code), save, then Stop and Run.

## Things to try

- Delete the `ERASE` lines: the dot leaves a trail, like the sketchpad.
- Change `DRAW`'s shade, or draw with shade 1 and 2 for a fading look.
- Add a new `.op` for a diagonal move with both ADDX and ADDY bits set.
- Open `gamecpu` and add a fifth button. The opcode is full, so you would need to fold the four
  button bits into a 2-bit code. That is a good exercise.

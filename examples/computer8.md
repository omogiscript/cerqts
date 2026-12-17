# computer8: an 8-bit computer

Copy it from the home screen, open it and press Run. No sketch or build step.

The counter is the program counter. The program is `computer8.bin`: bytes 0-255 are arguments,
bytes 256-511 are opcodes. On each clock edge A becomes A + argument (or just the argument).

| Opcode bit | Name | Effect                                   |
|------------|------|------------------------------------------|
| 0          | LOAD | A = argument instead of A + argument     |
| 1          | JUMP | PC = argument (A still adds it)          |
| 2          | OUT  | OUT register = A (the value before this instruction changes it) |
| 3          | PLOT | draw pixel x = A, y = OUT                |

Program:

    0  LOAD 0
    1  PLOT
    2  OUT
    3  ADD 4
    4  JUMP 1      (adds 1, so A grows by 5 per loop)

The screen fills a diagonal line, a few pixels apart at first, then the gaps close.
The hex display shows OUT. To change the speed, select the clock and press Up or Down.

## Your own instructions

`computer8.asm` names each instruction and holds the program. Edit `projects/computer8.asm` in any text editor, save, then Stop and Run. If you copied this example earlier, copy the `.asm` file into `projects` yourself.

`.op ADD 00000000 nnnnnnnn` means: the instruction `ADD` is these bits, with your number in place of the letters. `.lanes` says where each byte of an instruction goes, to match how your machine is wired.

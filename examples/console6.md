# console6: the time and a menu on the screen (level 6)

**console5** with the time and the table of the ten best runs drawn **on the game screen itself**, in decimal seconds.
Copy **console6** from the home screen and press **Run**.

- **While you play** the time you have survived is at the top middle of the screen: `012.3` is 12.3 seconds. It stops at 999.9.
- **When a chaser touches you** the screen is cleared and a **menu** shows the table: your time (top, still in its place) and the ten longest runs, best first, in two columns of five (`1` to `5` on the left, `6` to `10` on the right). After about 3 seconds the menu is wiped (a second or so) and the game starts again, with the time at 0.
- **At power-on** the menu shows first, so a table from an earlier session is on show before the first game.
- The face has X, Y and **T**, the time as four digits (`0123` is 12.3 seconds).

Seconds are counted from the clock: a tenth of a second is `HZ / 10` clocks, and `HZ` is 3000 in `console-tools/gen2.py` (the same as the clock of the example). If you change the clock part's frequency, change `HZ` there and run `python gen2.py --chip`, or the time runs fast or slow. They are seconds of simulated time, so if the app cannot keep up with the clock they pass slower than on a wall clock.

The table is kept in `projects/<project>.timehi.sav` and `projects/<project>.timelo.sav` (see console5.md; these are not the console5 files, because those hold frames). Delete them to clear the table. The score is the time as four decimal digits packed 4 bits each, so the 16-bit compare of console5 still orders the scores correctly.

## How the chip writes text

A **blitter** draws the text, in the clocks when the program is not plotting. It works through **cells**: a cell is a glyph of 3 x 5 pixels, 4 pixels apart across and 8 pixels apart down (the screen is 16 cells across and 8 down). Cell by cell it reads
- the cell's position and its source from a **layout**: 4 bytes per cell (position, source, 2 spare), from address 512 of the .bin,
- the glyph from a **font**: 8 bytes per character, from address 1024: one byte per row, bit 0 the left pixel, and the character number is 0 to 9 for the digits, 10 a point, 11 blank, 12 a dash.

The source says where the character comes from: a constant (stored xor 11, so that a record of zeros is a blank), a digit of the time, or a digit of one of the table's entries. The two table bytes are read from the RAM parts through the same address the table insert uses.

The layout and the font are **data in the program**: `.byte` lines at the end of `console6.asm`, written by `console-tools/program2.py` (`hud_cells()` and `GLYPHS`). They land at the flat addresses 512 and 1024 (the program itself is about 290 instructions, so it never reaches them), and three ROM 32K parts in the chip read them from the same .bin as the program. To change the look of the numbers, change `GLYPHS`; to move the time or the table, change `hud_cells()` (the cell positions, in cells), then run `python gen2.py` and copy the new .asm to your project. The chip itself does not change when the layout does, except that there are 75 cells (`HUD_CELLS`): more cells need a regenerated chip.

Which cells are drawn depends on three of the player's flags (flags are set with `SETF1`, cleared with `SETF0`, all with sprite 0 selected):

| Player flag | Meaning |
|-------------|---------|
| 0 | restarts the time (set at the start of a game, cleared at the top of the loop) |
| 1 | put this run into the table |
| 2 | menu: draw all cells, and freeze the time |
| 3 | wipe: draw the table's cells as blanks once |

With neither flag 2 nor flag 3 set only the five cells of the time (cells 0 to 4) are drawn, over and over; that is how it keeps up with the game.

The program waits for the menu and for the wipe by **reading flags of sprite 5**. Sprite 5 has no registers: its flag 0 reads "the menu has been up for about 3 seconds" and its flag 1 "the wipe is finished", straight from the chip (`SEL 5` then `JUMP_NF 0, menuwait`).

## What changed from console5

| Part | Job |
|------|-----|
| `div`, `bd00` to `bd33` | the time: a divider of HZ / 10 clocks, and four decimal digits (BCD) of 4 flip-flops each, with their carry logic |
| `mt` | counts the tenths of a second that the menu has been up |
| `bp0` to `bp4`, `bk0` to `bk6` | the blitter's pixel (5 bits: column, row) and cell (7 bits) counters |
| `rlp`, `rls`, `rfn` | three ROM 32K parts: cell position, cell source, font |
| `tbm`, `dtm`, `amx` | pick the table byte, the time byte, and the table address |
| `omux` | the screen's X, Y and shade pins come from the program or from the blitter, 16 bits wide; the write line is the clock itself |
| `w1`, `pdone` | the wipe has gone round once, and again |
| flags 2 and 3 of the player, `menu` and `wipe` | see above |

The frame counter and the binary readouts of console5 are gone (the time replaces them); the rank and score readouts R and S are gone too, because the menu shows the table.
The gates are now placed by a packer that fills every free spot of the face, because the chip has about 700 parts.

## Limits

- Not run in the app. The chip was checked on `console-tools/sim.py` (menu, wipe, time, table, two deaths in a row, 700 game frames). The first thing to look at in the app is whether the text is readable at the speed it draws: a full menu takes about 0.8 seconds to appear, and the time is redrawn about every tenth of a second.
- A chaser that passes over the time pixels erases some of them until the next refresh, and the time can cover a chaser for a moment.
- Every clock now writes to the screen (the write line is the clock), so the simulation does more work per clock than console5.
- Ten decimal digits of table, nine of time: a run past 999.9 seconds (about 16 minutes) wraps to 0.
- Ties go below the earlier run, and a time of 0.0 is never entered.

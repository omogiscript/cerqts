# console5: console4 plus a table of the ten longest runs (level 5)

Everything in **console4** (four chasers, the frame counter T), plus a table of the ten longest runs that is **kept between runs and between sessions**.
Copy **console5** from the home screen and press **Run**. When a chaser touches you, the length of that run (the counter's value, in frames) goes into the table if it is one of the ten longest.

The face has two more readouts next to T: **R** is a rank and **S** the score at that rank (hex, frames; about 28 a second at 3000 Hz).
While you play, R counts 1 to 10 and back, one rank about every 1.4 seconds, so S shows the best run, then the second best, and so on. (For the first second it shows rank 0, which is empty.)

## Where the scores are kept

The table lives in two **RAM 32K** parts inside the chip, one for the high byte and one for the low byte of each score, entries at addresses 1 to 10, best first. Both have a program name (`scorehi`, `scorelo`), and a RAM 32K **with a program name is now kept**: whenever it has been written to, the simulator saves it as

```
projects/<project>.scorehi.sav
projects/<project>.scorelo.sav
```

and power-on (Run) reads them back. To clear the table, delete those two files. A RAM 32K without a name behaves as before (cleared on every Run).

## How a score gets into the table

The hit routine sets the player's flag 1 (`SETF1 1`); the loop clears it again (`SETF0 1`). While it is set, a small sequencer built from gates and registers walks the table, starting from the counter's value, which does not change until the next `LATCH`:

```
S = this run's length
for each entry T from 1 to 10:
    if S > T:  write S into the entry, and S = the old T
```

So the new score slides in at its place and everything below it moves down one; the last one falls off. Each entry takes two clocks (first read T into a register, then, while the clock is low, write S to the entry if S > T, and at the next edge S takes T's old value), so the whole insert is about 25 clocks, and it is finished long before the counter resets. A tie goes below the earlier score. A run of 0 frames is never entered.

| Part | Job |
|------|-----|
| `sbH`, `sbL` | the two RAM 32K parts (the table) |
| `sreg` | S, the score being inserted: follows the counter until `go`, then only changes on a swap |
| `told` | T, the entry just read |
| `cmp` | a 16-bit adder: T + not S + 1 has no carry out exactly when S > T |
| `dmux` | chooses what S loads: the counter, or T |
| `si0` to `si3`, `ph` | the entry number and the two-clock phase |
| `amx` | the address: the entry being worked on, or the rank on show |
| `slowA`, `slowB`, `rank` | the slow count that steps the rank on show |
| `hexR`, `hexS` | the two readouts on the face |
| `go` | the player's flag 1 |

## The simulator change

This is the first level that needs a change in the simulator itself (`src/sim/logic.oms`): until now nothing was ever written back to disk.

- A RAM 32K can now carry a program name (it is in `isProgramMemory`, so the `L` key names it like a ROM).
- `Logic.reset()` reads `<project>.<name>.sav` into a named RAM 32K.
- A write sets `Block.dirty`; `advance()` ends with `keepRam()`, which saves every dirty named RAM 32K. A save happens only in a slice where a write happened, so a game that is not dying writes nothing.

## Limits

- Not yet built or run in the app: the OmniScript change is written by hand and has not been compiled; the circuit was checked on `console-tools/sim.py`, which also has RAM 32K now and keeps its contents in a dictionary the way the app keeps them in files (29 deaths in a row gave exactly the ten longest runs, sorted; a second run started with the table intact).
- The counter is 16 bits, so a run longer than 65535 frames (about 40 minutes) wraps to 0.
- The scores are frames, not seconds, and depend on the clock: 3000 Hz gives about 28 a second. If you change the clock, old scores are on another scale.
- Scores belong to the project (its name), so copying the chip to another project starts a new table.

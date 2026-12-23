# console8: event sounds (level 8)

**console7** with sound: the chip plays short patterns on a buzzer when something happens in the game.
Copy **console8** from the home screen and press **Run**. The board has a buzzer on the new `SND` pin (and a ground for it).

## The sounds

| Event | When | Sound |
|-------|------|-------|
| game start | a new game begins (after the menu, when the time restarts) | four notes going up |
| tier up | the chasers get faster (15, 30 and 60 seconds into a run) | two quick beeps |
| caught | you were caught and your run is not in the table | seven notes going down |
| in the table | you were caught and your run went into the table | a short rising jingle |

There is no sound at power-on, and a caught run of 0.0 seconds makes none.
If two events come together the later one starts its pattern again.

## What changed from console7

The chip has two new pins, so its face is a little taller: **SCLK** (input, the sound clock) and **SND** (output, the tone).
Inside it has about 150 more parts:

| Part | Job |
|------|-----|
| `sdv` | counts the sound clock to give a tick every 1/16 second (`SND_SU` clocks) |
| `tcn`, `sq` | the tone: `tcn` counts up and is reset when it equals the step's divisor, and `sq` flips each time. The tone is `SND_HZ / (2 * (divisor + 1))`; a divisor of 0 is a rest |
| `rsd`, `rsl` | two ROM 32K parts that read the pattern of the current step from the .bin: the divisor and the length |
| `act`, `id0`, `id1`, `st0` to `st2`, `lc0` to `lc3` | the sequencer: playing or not, the event, the step (up to 8 steps), and the count of ticks in the step |
| `pd`, `pb`, `pc0`, `pc1`, `made` | the event detectors: the restart flag has just risen, the table insert has just finished, the chasers' tier has gone up (a 2 bit count of the 15, 30 and 60 second signals), this run has been written into the table |

A pattern is up to 8 steps of (divisor, length). The length is in 1/16 seconds minus one, and 15 ends the pattern. The data is kept after the program, like the font of console6: the divisors at address 1280 and the lengths at 1344, `8 * event + step` bytes on. `PATTERNS` in `console-tools/program2.py` has them as frequencies and lengths in 1/16 s; the generator turns them into divisors.

## The pitch is coarse at 3000 Hz

The sound is driven by the sound clock, and on the example board that is the same 3000 Hz clock as the game. A tone is then `3000 / (2 N)`: 750, 500, 375, 300, 250, 214, 188 Hz ... Those are the notes that the patterns use. They sound like beeps, not like a tune.

For true notes give the sound chip a faster clock:
1. add a second clock part with a higher frequency (48000 Hz gives middle C as 261 Hz) and wire it to the chip's `SCLK` instead of the game clock;
2. set `SND_HZ` in `console-tools/program2.py` to that frequency;
3. run `python gen2.py --chip` and copy the new .asm and the chip.

`SCLK` must not be slower than `CLK`: the events are levels of the game's clock that the sound side samples. Whether the app can run a clock that fast is not known (it has not been tried).

## Limits

- Not run in the app, and I cannot hear anything: the circuit was checked only in the Python model, by counting the toggles of the tone (the start sound has 670 toggles and the table jingle 1128 where 670 and 1127 are expected, and they begin when the game starts and when you are caught). The tier sound and the caught sound (not in the table) were not checked.
- The buzzer's second pin goes to a ground part: that is a guess at how a logic-driven buzzer should be wired. If the board needs it done differently, only the board (`console8.omni`) changes.
- There is no mute switch. A switch in series with the buzzer would do it.
- The first step of a pattern can be up to one clock longer or shorter than it should (the tick counter restarts with each event, so this is small).

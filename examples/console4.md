# console4: four chasers and a frame counter (level 4)

**console3** with four chasers that each follow their own rule, and a counter that shows how long you have survived. Same screen, same keys. Copy **console4** from the home screen and press **Run**.

| Chaser | Shade | Rule |
|--------|-------|------|
| 1 Blinky (corner top right) | dark | Chases you, closing the gap in **X** first, then Y. Moves every other frame. |
| 2 Pinky (bottom left) | dark | Chases you, closing the gap in **Y** first, then X. Moves every other frame. |
| 3 Clyde (bottom right) | grey | Chases you while you are **far**, and wanders at random once you are **near**. |
| 4 Guard (top left) | grey | Wanders at random in its corner until you come **near**, then chases you. |

Near means within about 8 pixels on both axes. When any chaser touches you, you go back to the middle, all four go back to their corners, and the counter starts again.
The three readouts on the face are X, Y and **T**, the number of frames you have survived (hex; at the default 3000 Hz about 28 a second).

## What console4 adds to console3 (about 80 parts)

| Part | Job |
|------|-----|
| Fifth sprite slot | The select register is 3 bits wide (`SEL 0` to `SEL 4` are used, 5 to 7 are free). Each axis has a fifth register, one more mux and one more decoder output. |
| NEAR condition | Bit 6 of the condition byte, `_NR` and `_FR` (far = NEAR turned round). It checks that bits 5, 4 and 3 of the player-minus-chaser difference are all equal on both axes, which is the difference being -8 to 7. |
| RANDOM condition | Bit 7, `_RR _RL _RD _RU`. Eight flip-flops shift once per frame (on `LATCH`) with an XNOR feedback of bits 7, 5, 4 and 3; the two lowest bits are this frame's direction, and the ext sign and axis say which of the four directions an instruction is for. Exactly one of the four runs. |
| Y first | ext bit 5 on a chase instruction (`_YR _YL _YD _YU`) closes the Y gap first. Two gates decide which axis is allowed to step. |
| Frame counter | A 16-bit counter clocked by `LATCH`. Its reset comes from the **player's flag 0**: the hit routine does `SETF1 0`, the next `LATCH` resets the counter, and the loop clears the flag again with `SETF0 0`. |

## A chaser with two moods (Clyde)

```
        SEL        3
        TOG        0               ; moves every other frame
        JUMP_NF    0, skip3
        (rub out the ring)
        JUMP_NR    wander3         ; you are near: wander instead
        ADDY_CD    1               ; chase, X first
        ADDY_CU    255
        ADDX_CR    1
        ADDX_CL    255
        JUMP       draw3
wander3: ADDX_RR   1               ; one of these four runs: the random bits say which
        ADDX_RL    255
        ADDY_RD    1
        ADDY_RU    255
        (the same four again: two pixels this frame)
draw3:  (draw the ring)
skip3:  JUMP_HIT   hit
```

An instruction has one condition, so "chase only when far" is done with a jump over the chase steps rather than a second test.

## The program

The program starts with `JUMP hit`: the hit routine draws everything for the first time (the screen starts blank, so rubbing out first does no harm) and sets the counter's reset.
The hit routine sits **after** the loop, because a jump can only reach 0 to 255 and the loop has labels in it; the code after the last label may be longer.

## Things to try

- Remove `TOG` and `JUMP_NF` from Blinky: it is as fast as you.
- Change `WANDER_STEPS` in `console-tools/program2.py` for a nervous Guard.
- Give Guard `mode='chase'` and a different corner, or change the near distance (the three bits tested are in `gen2.py`, `eight()`).
- Next: a high score. The counter value is already there; keeping the best needs a compare and somewhere to keep it.

## Limits

Same as console3. Two chasers that end up on the same pixel stay stacked (they follow the same rules); one shows and the other is hidden until you touch them. The near test is slightly lopsided: a chaser 8 below or to the right is still far, 8 above or to the left is near. A level-4 loop is about 170 instructions, so a frame takes 170 clocks when the chasers move and about 60 when they skip.

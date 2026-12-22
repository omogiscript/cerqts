# console7: chasers that speed up, and one that aims ahead (level 7)

**console6** with two new rules, so that holding one direction at a steady pace no longer works.
Copy **console7** from the home screen and press **Run**.

## 1. The chasers speed up with the time

Your speed never changes (one pixel a frame). The chasers' does, with the time you have survived (the time on the screen):

| Time survived | Blinky and Pinky | Clyde and Guard |
|---------------|------------------|-----------------|
| 0 to 15 s | every other frame | every other frame |
| 15 to 30 s | 3 frames of 4 | every other frame |
| 30 to 60 s | every frame (as fast as you) | 3 frames of 4 |
| 60 s and more | every frame | every frame |

The thresholds are in the circuit, in `console-tools/gen2.py` (`t15`, `t30`, `t60`, in the level 7 block); the tiers for each pair are the two calls of `skip(...)` there. The frame counter that tells "which frames" is 2 bits (`fp0`, `fp1`), one step for each `LATCH`.

## 2. Pinky aims ahead

Pinky (sprite 2) no longer chases where you are, but where you are **going**: 8 pixels ahead of the direction you hold (right, left, down or up). So running in a straight line runs you into Pinky. When you hold nothing, or when you are within about 8 pixels of her (the NEAR test of console4), she chases you directly, so she does not overshoot. The other three chase as before.

Two adders (`ldX`, `ldY`) add the lead to the difference "player minus chaser" that the chase already used: `ld = (player - chaser) + lead`, where the lead is 8 (`00001000`) or -8 (`11111000`) while Pinky is selected, and 0 for everyone else. The hit test and the NEAR test still use the real position.

## How the program reads the speed

An instruction has one condition and the program cannot read the time, so the chip hands the two "skip this frame" signals to the program as **flags of sprite 6**. Sprite 6 has no registers, like sprite 5 (see console6.md). At the top of each chaser:

```
        SEL      6
        JUMP_F   0, skip1       ; flag 0: Blinky and Pinky skip this frame (flag 1 for Clyde and Guard)
        SEL      1
        ... rub out, move, draw ...
skip1:  SEL      1              ; the hit test looks at the selected sprite
        JUMP_HIT hit
```

A chaser that skips still gets its hit test (you can walk into it). console6 had `TOG` and `JUMP_NF` here, with a flag of its own that flipped every frame: that is gone.

## Limits

- Not run: written and generated, not tested (the generator's checks passed: the parts fit in the face, every jump is below 256).
- Pinky's lead follows the keys that are held when the frame starts. If two opposite keys are held (right and left) the lead is -8 for that axis. A diagonal (two keys of different axes) leads on both axes.
- While Pinky is mid-step, the lead can switch off when she becomes near, so in rare frames she moves on both axes.
- The 3-of-4 pattern is frames 0, 1, 2 of each four, which may look uneven.
- 755 parts; the generator places the gates (see console6.md).

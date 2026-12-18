# console3: chase (level 3)

**console2** plus a mob that comes after you. Same screen, same keys. Copy **console3** from the home screen and press **Run**.
Mob 1 still walks round its box along the top and mob 3 still bounces diagonally, but mob 2 is now a **chaser**: it steps towards
you, one pixel along one axis at a time (never diagonally), and it moves every other frame, so you can outrun it. When it or any other
mob touches you, you go back to the middle and the chaser goes back to its corner.

The chaser first closes the gap in Y when you are lined up in X, and otherwise closes the gap in X. The comparison counts round the 64 pixel edge,
so it takes the short way across the wrapped screen.

## What console3 adds to console2 (about 35 parts)

| Part | Job |
|------|-----|
| Chase comparators | The hit detector already subtracts the selected mob from the player. Chase reads the same two differences: is each one zero, and is bit 5 set (the player is on the lower side)? A few gates combine that into "player is to the right / left / below (and lined up in X) / above (lined up in X)". |
| CHASE condition | A sixth bit in the condition byte. The ext bits for axis and sign pick one of `_CR _CL _CD _CU`. |
| Toggle | Two gates: a flag write whose value is "the opposite of the flag". `TOG 0` flips flag 0 each frame, and `JUMP_NF 0, skip` jumps past the chaser's move when it is clear. That is how it moves every other frame. |

## The chaser's step

```
        SEL        2
        TOG        0               ; flag 0 flips every frame ...
        JUMP_NF    0, skip2        ; ... and the chaser only moves when it is set
        (rub out the ring, back to the centre)
        ADDY_CD    1               ; player below and lined up in x: down
        ADDY_CU    255
        ADDX_CR    1               ; player to the right: right
        ADDX_CL    255
        (draw the ring)
skip2:  JUMP_HIT   hit
```

The Y steps come first on purpose. The tests are made again for each instruction, so if X went first and made the mob lined up, the Y step would run too and the mob would
move diagonally. In this order at most one of the four runs.

## Things to try

- Move the chaser every frame (delete the `TOG` and `JUMP_NF` lines): it is as fast as you, so you can only keep your distance in a straight line.
- Make it faster than you: two steps per frame (repeat the four step lines), though it then steps over you in the middle of a move.
- Let mob 3 chase too. The chip has the logic for any sprite, so it is a program change: copy the chaser block, change `SEL`, and give it its own flag 0 as the toggle.
- Next level: a score, several mobs, or sound.

## Limits

Same as console2. The chaser can run over the other mobs, which rub out some of each other's pixels for a frame; they redraw on their next step.

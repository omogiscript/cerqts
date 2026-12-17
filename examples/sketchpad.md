# Sketchpad: a tiny drawing console

Press Run, then:

- **Right arrow** moves the pen right and **Down arrow** moves it down, one pixel per press. It wraps round at the edges.
- Hold **B** (the X key) while moving to rub out.
- Stop and Run again to clear the screen.

## How it works

| Part | Job |
| --- | --- |
| Gamepad | Turns keys into signals that are on or off |
| Counter (upper) | Counts Right presses. Its number is the pen’s column, X |
| Counter (lower) | Counts Down presses. Its number is the pen’s row, Y |
| NOT | Gives the dark shade unless B is held |
| Clock | Tells the screen to draw, 100 times a second |
| Screen 64 | Keeps each pixel drawn at X, Y |

The counters only count up, which is why there is no left or up yet.

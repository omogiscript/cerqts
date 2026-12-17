# Sketchpad: a tiny drawing console

Copy **sketchpad** from the home screen (or open `examples/sketchpad.omni`), then press **Run**.

## Controls

| Action | How |
|--------|-----|
| Move right | **Right** on the pad (arrow key) |
| Move down | **Down** on the pad |
| Erase | Hold **B** while moving |
| Clear | Stop and Run again |

The counters only count up, so there is no left or up yet. That is intentional and easy to extend.

## Parts

| Part | Job |
|------|-----|
| **gamepads.classic** | Buttons with key bindings. Needs 5V and GND. |
| **Counter (upper)** | X position (column). Clocked by Right. |
| **Counter (lower)** | Y position (row). Clocked by Down. |
| **NOT** | Inverts B so the screen draws dark while B is held. |
| **Clock** | ~100 Hz; clocks the screen write-enable so each move sticks. |
| **Screen 64** | 64×64, 4 shades. Writes pixel at X,Y when WE rises. |
| **Power supply (5 V) + Ground** | Power for the gamepad chip. |

## How to extend it

- Swap `gamepads.classic` for `gamepads.dpad` (fewer buttons) or `gamepads.snes` / arcade.
- Wire **Left** / **Up** into load-or-decrement logic, or replace the counters with your own cpu8 program.
- Change the Clock rate (select it, Up/Down) to draw faster or slower.
- Open the gamepad chip (select it, Enter) to see or edit the buttons and key bindings.

This is the smallest “buttons + screen” project that runs with the current chip library.

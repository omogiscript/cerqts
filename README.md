# cerqts

**Design the chips, write the game, build the machine around it.** cerqts is a desktop circuit, computer and machine designer written entirely in [Omogiscript](https://github.com/omogiscript/omogiscript). Draw a circuit, write code for it and watch it run, whether the brain is a real ATmega328P executing your compiled Arduino sketch or a CPU you built from gates.

It ships with a game console made only of logic parts, running a game with four chasers that speed up and aim ahead, an on-screen timer, a saved high-score table and sound. Every chip in it can be opened and watched while it runs.

- **Real Arduino, real code.** A cycle-level ATmega328P core runs the HEX your sketch builds to, wired into an analog circuit solver with LEDs, servos, buzzers, an OLED, LED strips, shift registers, potentiometers and a scope.
- **Your own architecture.** Build a CPU from gates, flip-flops, registers, an adder and memory, write its instruction set, and program it with an assembler you define. `computer8` is an 8-bit computer and the `console` examples are small game computers, all made of logic parts, and every one of them can be opened and read.
- **Everything composes.** Select a circuit, press **Make chip**, and it becomes a part with its own pins, package and face. Chips go inside chips to any depth. The Uno is not built in: `uno_board` is a chip made from an ATmega and ordinary parts, and you can open it.
- **One board, 2D and 3D.** Build once and switch views. The 3D view is the same workspace: place, drag, wire and press buttons there too.
- **See inside while it runs.** Look inside a chip with its live circuit, or make it see-through so the circuit is drawn inside its own shape among the other parts. Pause, step by instruction or by clock edge, and inspect the CPU and SRAM.
- **Built to scale.** There are no fixed limits on chips, parts or nesting depth, and the editor stays usable on large circuits (zoom from the whole machine down to a single wire, with level of detail and a route cache).
- **Real sizes.** Lengths are in millimetres, pins sit 2.54 mm apart, and a finished chip gets a DIP package or keeps the outline you drew.

Circuits can also move things. Put **Body**, **Wheel**, **Hinge**, **Slider**, **Propeller**, **Wing** and **Tail** parts in chips, place them in an arena and drive them from your circuit. Nothing in the engine knows what a car, an arm or a plane is (physics by [yaphe-engine](https://github.com/omogiscript/yaphe-engine)). This is the newest part.

## Things to try

Copy any of these from **Examples** on the home screen.

| Example | What it shows |
| --- | --- |
| [console8](examples/console8.md) | The full game console: its own CPU, game, menu, high scores kept between sessions, and sound |
| [console](examples/console.md) to [console7](examples/console7.md) | The same machine built up level by level, from one movable diamond |
| [computer8](examples/computer8.md) | An 8-bit computer from logic parts, with your own instruction set and assembler |
| [plotter](examples/plotter.md) | That processor packed into one 18-pin chip and used in a new project |
| [sketchpad](examples/sketchpad.md) | A small drawing toy with a gamepad |
| remote_car | A four-wheeled car driven by radio |
| arm | A two-joint arm made of two chips, one inside the other |
| drone, plane | Flying machines built from propellers and wings |
| train | An engine and carriages |
| blink, pot_dimmer, oled_checker and more | Arduino sketches running on the simulated ATmega328P |

To learn how the console was made, read [the guide to building a CPU and a game console](cerqts_consoles_and_cpus_guide.txt).

## Running it

From the repository root (the app looks for `examples/`, `chips/` and `projects/` there):

```powershell
oms --execute src\main.oms
```

The app runs on Windows. The physics package is expected at `../yaphe-oms/yaphe-engine` (see `omogi.json`). Building sketches needs `arduino-cli`; the app offers to install it.

## First circuit

1. On the home screen, copy an example such as `blink`.
2. Press **Code**, then **Build**, and go back to the circuit.
3. Press **Run** (or Space).
4. Press the round **3D** button at the bottom right to see the same board in 3D.

## 2D and 3D

The round button at the bottom right switches views. The toolbars, tabs, parts list, inspector and keys are the same in both, so nothing has to be built twice.

| View | Tools around the button |
| --- | --- |
| 2D | Fit, Draw, Probe, Info (inspector), Snap |
| 3D | Fit, Top, Follow, zoom in, zoom out |

Something with buttons on its face opens in **Object view** (button at the top left), which shows a chip tab as the finished thing: a case in the shape of its drawing, with a key cap for each button on its face. Click a cap to press it. **Glass** opens the case to show the circuit inside.

In 3D, drag empty board or right-drag to turn and use the wheel to zoom. **Follow** keeps the camera on the selected part or a moving body. A see-through chip is an open tray with its circuit drawn flat inside. **Look inside** opens the 2D inside view, and **Back** returns to 3D.

`oms --execute src\view3d.oms [project.omni]` opens a read-only 3D viewer on its own.

## What works

| Area | What you get | State |
| --- | --- | --- |
| Editor | Place, wire, buses, multi-select, copy and paste, undo and redo, save and load | Works |
| Sketches | Code view, build to HEX, serial monitor | Works |
| AVR | ATmega328P core, as a bare chip or inside the `uno_board` chip | Works; no SPI, watchdog, EEPROM, input capture or TWI receive |
| Analog parts | LED, resistor, capacitor, pot, button, scope probe | Works |
| Devices | Servo, buzzer, 7-segment, OLED, LED strip, 74HC595 | Works, with wiring limits (see [GAPS.md](GAPS.md)) |
| Logic | Gates, flip-flop, clock, registers, adder, counter, mux, RAM, ROM, screen | Works |
| Your own chips | Make chip, outline drawn on the workspace, displays on the face | Works |
| Debugging | Pause, instruction and clock stepping, CPU inspector | Works |
| Physics | Bodies, wheels, motor hinges and sliders, built from the chips in an arena | Early; sliders untested |
| Look inside a chip | Live read-only view of its circuit | Works |
| See through a chip | Its circuit drawn live inside its own shape, among the other parts | New |
| SRAM viewer | SRAM tab in the inspector | Works |
| 3D view | The same board in 3D, with editing, follow and see-through | New |

## Tabs

The **+** tab adds a sub-project (gamepad, keyboard...). Give it Chip pins, then place it in **Main** from the Chips tab. Tabs are saved as `chips/<project>.<tab>.chip`. Switching tabs saves, and starts a new undo history.

## Screen and gamepad

Under **Blocks**, **Screen GB** is a 160x144 screen with 4 shades and **Gamepad** turns the keyboard into eight outputs: arrows, Z (A), X (B), C (Select) and Enter (Start). While a circuit with a gamepad runs, the arrows and Enter go to the gamepad instead of scrolling and editing. Neither part can be shown on a chip’s face yet.

## More than one chip

Place a second ATmega328P (or `uno_board`) and wire it up. The first chip placed uses the project's sketch. Chips 2 to 4 load `projects/<name>.chip2.hex` (`chip3`, `chip4`), or the first chip’s program if there is no such file. To write a chip’s sketch, select it and press **Code**, then **Build**. With nothing selected, **Code** edits the first chip’s sketch. Each chip is labelled with its number. Select one to see it in the inspector. The serial monitor and **T** follow the selected chip. The servo, buzzer, display, LED strip and shift register work with the first chip only.

## Keys

| Key | Action |
| --- | --- |
| Space | Run or stop (Enter too, with nothing selected) |
| Esc | Stop |
| K / N / M | Pause, one instruction, next clock edge |
| I | Inspector (CPU and SRAM tabs) |
| R | Rotate the selected part |
| V | See through the selected chip, or make it solid again |
| Up / Down, Enter | Change or type a value |
| F | Fit the circuit to the window |
| Arrows | Scroll the view (Up / Down only with nothing selected) |
| W | Switch between square and straight wires |
| P | Probe |
| T | Send a line over serial |
| H | Help |

In the SRAM tab, the mouse wheel scrolls, **Stack** jumps to the stack pointer, yellow bytes were changed by the last step and blue bytes are on the stack.

## Real sizes, boards and chips

Lengths are in mm: chip pins are 2.54 mm apart. Selecting a part shows its real size. **Make chip** asks which you are making. A **Board** is sized to hold its parts where you placed them; with a shape drawn it can be bigger, never smaller. A **Chip** gets a DIP package for its pin count, or keeps the body you drew. Gates and blocks have no real size. The canvas itself still shows schematic symbols, not true-size footprints.

## Drawing a chip's outline

Press **Draw**, draw around your circuit on the workspace and put the **Chip pin** parts on the outline: that is where the finished part's pins are. Select a lamp, LED or display and press **O** to show it on the face. A board comes out 1:1; a chip is fitted to its DIP package and its pins take the nearest package positions.

With **Move**, a selected shape has handles. Drag a square to resize it (**Ctrl** keeps a rectangle’s proportions, or a line to 15° steps). Drag the green dot to turn a rectangle in 15° steps (**Ctrl**: 1°), or press **R**. Sizes are shown in mm.

## Limits

Chips, parts, nesting depth and analog circuit size have no fixed limit; memory and speed set the ceiling (a pin name allows 4096 pins per chip). Four AVR chips per circuit, and some devices are still counted: see GAPS. Logic advances in 1 ms slices and PWM is averaged over each slice. The full list is in [GAPS.md](GAPS.md).

## Input

Gamepads (Blocks tab): each type has its own button.

| Type | Pins | Keys |
|---|---|---|
| Classic | 8 | arrows, Z = A, X = B, C = Select, Enter = Start |
| SNES | 12 | Classic, plus A = X, S = Y, Q = L, W = R |
| Arcade | 12 | arrows, Z X C A S D = buttons 1-6, Enter = Start, 5 = Coin |
| D-pad | 4 | arrows |
| Keypad | 16 | 0-9 and A-F |
| Player 2 | 8 | J L I K = move, N = A, M = B, U = Select, O = Start |
| PS pad | 48 | arrows, Z X C V = Cross Circle Square Triangle, Q E = L1 R1, 1 3 = L2 R2, 5 = Select, Enter = Start, F H = L3 R3, sticks WASD and IJKL |
| Stick | 17 | F = SW, stick WASD |

Sticks give 8 bits per axis (128 = centre, 0 = left or up). Drag them with the mouse or use the keys.

Dial (pot) (Parts tab): drag it left or right while running. It stays where you leave it.

Joystick (Parts tab): the analog module for an Arduino. Wire GND and 5V; X and Y give 0 to 5 V, SW connects to ground while its bound key is held (select it, press Enter).

Keyboard: D0..D7 hold the character code of the last key (Up 17, Down 18, Left 19, Right 20, Enter 13, Backspace 8), DOWN is 1 while it is held. While it runs, keys go to the circuit: stop with the Run button.

## Layout

```
  src/main.oms    entry point
  src/app/        home screen, projects, title bar, Code view, workspace
  src/board/      the editor: board.oms holds struct Board's fields and includes
                  one file per job (file, geometry, wires, edit, keys, inside, ...)
  src/design/     part kinds and pins (model), saved projects, chips, faces, help
  src/sim/        rig (+ rig/), logic, netlist, analog solver (spice), session, chip
  src/devices/    pulse meter, 74HC595 and strips, buzzer, OLED
  src/code/       assembler, sketch build, host OS, text editor
  src/view3d_scene.oms  the 3D scene (view3d.oms: the standalone viewer)
  src/avr/        AVR core (cpu.oms + cpu/) and HEX loader
  src/tools/      demo runners (demo, s2, rc, oledwin)
  examples/       sketches, circuits and the computers, consoles and machines
  chips/          saved chips
  docs/           plan
```

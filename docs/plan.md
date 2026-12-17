# Omni Sim: product and build plan

Prepared for Davis · 14 December 2026

## What we are building

An offline desktop app where you draw a circuit, write an Arduino sketch and run both together. It takes real electrical simulation from SimulIDE and ease of use from Wokwi. Windows comes first, then Linux and Android. There is one application from the first milestone on, and no separate demo windows.

**Version 1 is done when** a new user can do all of this without editing source code:

1. Place an Uno and parts, drag, rotate and wire them, and undo any step.
2. Write a sketch, compile it in the app and run it.
3. Press buttons, turn potentiometers and watch LEDs, a servo, a buzzer, an OLED and an LED strip respond.
4. Probe any wire with a scope and read the serial monitor.
5. Save the project, close the app and reopen it unchanged.

Later: designing your own board around a bare ATmega328P, robot physics, Mega and Nano, RP2040 and 3D. A bare chip is just another part, so the design below allows for it.

## Where we are

This comes from reading your files and a 14 December copy of `omogiscript/omogiscript`. Nothing was compiled or run.

| Area | State | What happens to it |
| --- | --- | --- |
| AVR core (`cpu.oms`) | Broad. SPI, TWI receive, EEPROM and watchdog are missing | Keep, add tests, fill gaps as parts need them |
| Circuit solver (`spice.oms`) | Many part types, fixed limits of 160 parts and 48 unknowns | Keep the maths, make it dynamic, test it |
| HEX loader | Present | Keep |
| Servo, buzzer and OLED logic | Tied to demo wiring | Turn into parts |
| Demo windows | Hand-drawn, fixed connections | Delete once the app replaces them |
| Editor, netlist, project files, code panel | Absent | Build |

The engine already has much of what an editor needs: left and right mouse, double-click, wheel, keyboard, clipboard, cursor shapes, lines, rounded shapes, clipping, SVG images, widgets, a UI library, JSON, process launching and a test harness. An Android soft keyboard also exists. That APIs exist does not show they work together, so milestone 0 checks it.

## Architecture

Data moves one way:

**Project** (what you drew) → **netlist** (what is connected) → **simulation** (chip, circuit and parts on one clock) → **views** (canvas, scope, serial)

- **The project is the only source of truth.** It holds parts, positions, properties, wires and the sketch. It is saved as versioned JSON.
- **Every edit is a command**, so undo and redo work from the start.
- **Each part type is one module.** It declares pins, properties, SVG artwork, its electrical model, its behaviour and its mouse interaction. Adding a part should not mean editing the editor or the simulator.
- **The netlist is rebuilt from wires.** Connected pins are grouped into nets, and problems such as a short or missing ground are reported.
- **One clock in nanoseconds drives everything.** The chip runs up to the next event. A pin change updates the circuit at that exact time, not as a 1 ms average as the current RC demo does.
- **A chip output is a voltage with a small source resistance.** Inputs and the ADC read voltages back from the circuit.
- **The simulation never calls drawing code**, so it can be tested with no window and moved to its own thread later.

## Source layout

| Folder | Contents |
| --- | --- |
| `src/app/` | Startup, menus, commands, settings |
| `src/model/` | Project, parts, wires, undo, save and load |
| `src/editor/` | Canvas, pan and zoom, selection, wire routing |
| `src/sim/` | Clock, netlist, solver, AVR core |
| `src/parts/` | One module and artwork file per part |
| `src/panels/` | Palette, properties, code, serial, scope, registers |
| `tests/` | Headless tests and sample projects |

## Milestones

Each one adds to the same app. It is finished only when its check passes on your machine.

| # | Delivers | Finished when |
| --- | --- | --- |
| 0 | App shell: toolbar, palette, canvas, property panel. Existing code moved into the layout and compiling | Panels resize, pan and zoom work, text stays readable, a text box accepts typing |
| 1 | Editor: place, move, rotate, delete, wire, undo, save, load | You rebuild the two-potentiometer and LED strip diagram from your Wokwi screenshot, reopen it, and it is identical |
| 2 | Netlist and live simulation with Uno, LED, resistor, ground; load a HEX | Blink works on a circuit you drew. Deleting a wire stops the LED. Another pin works with a matching sketch |
| 3 | Button, potentiometer, capacitor, scope probe, serial monitor, warnings | An RC curve matches the formula within 2%, and a button sketch prints to serial |
| 4 | Code editor and in-app compile with a bundled AVR toolchain | A new sketch compiles and runs offline; errors point to the right line |
| 5 | Servo, buzzer with sound, OLED, LED strip, seven-segment, 74HC595 | A sample project for each runs from the open-file dialog |
| 6 | Release: speed, autosave, crash recovery, examples, installer | A clean Windows PC installs it and completes the version 1 list |

SPI and SPI displays, such as the screen in your SimulIDE picture, follow version 1. So do the op-amp oscillator example and the register table, unless you want them sooner.

## Rules that keep it a real app

- The main branch always builds and opens.
- No fixed wiring or fixed screen positions in application code. Sample circuits are project files.
- The solver is checked against circuits with known answers. CPU instructions are checked against the data sheet.
- Every engine problem is written in `GAPS.md` with a small reproduction.
- A milestone is not reported as done until you have run its check.

## Main risks

| Risk | Response |
| --- | --- |
| I have not compiled any of this code with your engine | Work in small steps and fix compile errors before adding more |
| The UI library and canvas drawing may not layer cleanly. Built-in widgets draw above everything | Settle this in milestone 0, with our own panels as the fallback |
| Real-time speed with many parts or fast PWM | Measure from milestone 2, solve only the parts of the circuit that changed, then add a thread |
| Bundling the compiler and Arduino core adds size and licence duties | Check the licences before milestone 4; HEX loading keeps working meanwhile |
| Scope growth | New parts and boards wait until version 1 ships |

## Next step

Milestone 0: create the app layout, move `cpu.oms`, `hex.oms` and `spice.oms` into `src/sim/`, and build the empty shell with pan and zoom. You compile it and send back any errors.

# GAPS

## Engine
- (none logged yet)

## Standard library
- (none logged yet)

## Compiler
- (none logged yet)

## Limits and notes
- See-through chips. Chips nested inside show as solid. A board shows real body sizes, but pin positions are the schematic ones squeezed onto the body, not real footprints. Projects saved with a see-through chip do not load that part in older builds.
- Looking inside a chip. The view is read-only, draws wires without bus grouping, and shows 7-segment and other animated analog parts as plain boxes.
- The inspector panel. It shows top-level parts only.
- Chip face displays, and pause / step. Only parts placed directly in a chip can show on its face, not those of chips nested inside it.
- Chip shape editor (`face.oms`, hooks in board/chips/app). Text in a chip drawing does not scale or rotate with the view. LEDs and screens inside a chip are still not shown on its face.
- No fixed limit on chips, parts, depth, blocks, nets or solver elements (4096 pins per chip, about 500,000 parts from the pin naming). The solver matrix is dense, so large analog circuits are slow. Memory/block parts: (RAM 256 and ROM 32K load `projects/<name>.bin`); blocks and screens inside a chip simulate but are not drawn, 64 gate/analog crossings, four AVR chips per circuit (devices and serial work with the first only). Logic advances with Run in 1 ms slices; at most 64 clock edges per slice. LEDs, scope and probe do not work on parts or wires inside a chip.
- A chip is found by its file name, so renaming `chips/x.chip` breaks projects that use it. Editing a chip means editing the project it was made from and pressing Make chip again.

- `sketch.oms`, `editor.oms` and the Code view in `app.oms`. They use `standard/1/Process.oms` (`spawn`, `Child.waitMs`, `getEnv`), character literals such as '\\n', and a 32 KB array local.

## Examples
- `examples/` holds seven circuits with their sketches (blink, button_serial, pot_dimmer, servo_sweep, counter_7seg, led_strip, oled_checker). The home screen copies one into `projects/`; nothing is compiled for you, so open it, press Code, Build, then Run. Parts are placed by hand-written coordinates, so expect to nudge them.
- `servo_sweep` needs the Servo library (a separate download; the installer now runs `arduino-cli lib install Servo`, older installs need it run by hand) and `oled_checker` needs Wire (part of the AVR core). Whether cpu.oms runs their interrupt-driven code is untested (GAPS above: TWI is incomplete). `led_strip` is tuned to the simulator, not to a real strip.

- Safe save, autosave and crash recovery (board.oms `writeFile`/`save`/`dirty`, app.oms `autosave`/`recoverPath`).

- UI restyle, the custom title bar (`App.chrome`: window buttons, drag, edge resize, `setDecorated(false)`), fitted buttons and the board grid.

## Sketch build
- `host.oms` finds the OS at run time (OS variable = Windows, /system/bin/sh = Android, else Linux/macOS). It needs `Process.oms` to work on the target: the Linux and Android overlays are in the engine repo, not applied here.
- arduino-cli is looked up in `tools/<windows|posix>/`, then `OMNISIM_ARDUINO_CLI`, then PATH. If none is found the Build button becomes "Install Arduino tools", which downloads it from downloads.arduino.cc (needs internet) and installs the AVR core into Arduino's default per-user folder. The download addresses were not checked. Nothing is bundled.
- Android cannot build: Build is replaced by a note. Edit the sketch, compile elsewhere, copy the .hex into `projects/<name>.hex`.
- macOS is treated like Linux and was never considered further; `tools/posix` serves both.
- Deleting a project leaves its sketch folder; a new project with the same name picks it up.
- A failed build keeps the previous `projects/<name>.hex`, so Run uses the old program.
- The editor has no mouse cursor placement, selection, clipboard, undo or highlighting. ASCII typing only.

- Pin table and clock (plan step 1). `model.oms` now derives `unoPort/unoBit/unoAnalog` from the real ATmega328P DIP table (`chipPort/chipBit/chipAnalog`, `digitalChipPin`, `unoChipPin`); the results were checked against the old hand-written mapping for all 23 slots outside the engine. `M.ATMEGA` (kind 13, 28 slots = DIP pin - 1) exists as data only: no UI button, no drawing, no netlist or rig handling yet. `Rig.clockHz` replaces `SLICE_CYCLES`, and `Meter.clock` replaces the 16 MHz constants in `hertz`, `angle` and `active` (default 16 MHz, so `s2.oms`, `demo.oms` and `rc.oms` behave as before; `rc.oms` and `demo.oms` still run 16000-cycle slices). New test `tests/avr_instr/pins_test.oms`, added to `run_all.ps1`.
- `netlist_test.oms` and `rig_test.oms` indexed pins with `part * 16` while `M.SLOTS` is 32; changed to `M.SLOTS`.

- Bare chip and plain parts (plan steps 2 and 3). `rig.oms` now runs "the chip" = the first Uno or `M.ATMEGA` part in the project (`Rig.chip`, `chipKind`); the per-slot arrays are still shared, so only one chip runs. A bare ATmega runs only while VCC (DIP 7) and GND (DIP 8) are on separate nets with 4 V or more across them and RESET (DIP 1) is above 60% of that voltage (an unwired RESET counts as high). Losing power or pulling RESET low stops the chip and floats its pins; coming back calls `cpu.reset()` (flash is kept) and starts from address 0. Chip clock: `M.XTAL` wired across XTAL1/XTAL2 (DIP 9, 10) sets it from its value, otherwise 8 MHz (`Rig.updateClock`). An Uno keeps `clockHz` (16 MHz).
- Bare chip limits: the Norton output sources reference global ground, not the chip's own GND pin; AVCC (DIP 20) and the second GND (DIP 22) are not checked; RESET and PB6/PB7 are not usable as GPIO; the chip's own pull-up on RESET is not a solver element. The first slice after power-up is not run (power is read from the solve that follows it). Any wiring change rebuilds the circuit, which power-cycles a bare chip.
- `M.REG` (5 V regulator, 1 ohm in series at OUT) ignores its IN pin, since there is no battery or VIN part yet; it only needs GND on the ground net. `M.XTAL` has no solver element. Palette buttons for ATmega328P, Crystal and 5V regulator sit at y = 524, 560 and 596 and may be off screen in a short window. Saved projects store the crystal frequency (Hz) and regulator volts in the part's `val`.

## Simulator (not a language gap)
- Chip and circuit run in 1 ms slices. A PWM pin is its duty over the slice, not its edges, so a fast PWM into an RC filter is averaged, and a PWM LED's current is the average of 1 ms solves.
- LEDs, the scope and the ADC only work while Run is on; with the chip stopped the Uno 5V rail is not simulated.
- Chip pin model: outputs 25 ohm, 5V rail 1 ohm, input pull-up 30 kohm, digital input threshold 2.5 V. A0 and A1 read a voltage and draw no current. The ADC reference is whatever cpu.oms uses (not rechecked).
- Rebuilding the circuit (any wire or part kind change) empties the capacitors.
- The Uno part has D0-D13, A0-A5, 5V, 3V3 and GND; VIN is missing. D0/D1 as serial lines are not driven onto the circuit (not checked).
- Servo and buzzer read their signal only when it is wired straight to an Uno pin (not through a resistor or transistor), and draw no current. At most 16 of them.
- OLED, LED strip and 74HC595.
- OLED works only with SDA on A4 and SCL on A5, address 0x3C, horizontal addressing (at most 2). Strip is 8 WS2812 pixels with no DOUT. 74HC595 has no OE, MR or QH' (so no chaining); its inputs must be wired straight to Uno pins. At most 4 strips and 4 chips; parts past a limit do nothing.
- The strip and the display draw no current.
- The buzzer plays a generated square wave (`buzzer.oms`) at the measured frequency, 20 Hz to 20 kHz, while it has voltage across it. It needs `Tone` in `standard/1/Audio.oms` and the extra `ma_waveform_*` / `ma_sound_init_from_data_source` / `ma_sound_set_pitch` externs in `standard/1/c/miniaudio.oms`; whether `miniaudio.dll` exports those symbols is unchecked (send `dependencies/miniaudio/miniaudio_dll.c`). The engine is never freed (process exit), and `Meter.hertz` still assumes 16 MHz.
- Pot is fixed at 10 kohm, resistor and capacitor values step in E12 with the arrow keys; Enter on a selected resistor or capacitor types a value.
- A button is a plain switch. A mouse press only reaches it while Run is on.
- HEX loading: Run uses `projects/<name>.hex` if it exists, else the built-in demo. There is no file picker.
- Missing in cpu.oms: TWI, SPI, watchdog, EEPROM, input capture, ADC auto-trigger, RX overrun, sleep.
- USART timing assumes 8N1.
- Serial: T sends one typed line plus a newline (ASCII only); sent text is not echoed in the monitor.
- The solver still has the fixed limits (160 elements, 48 unknowns); the editor allows 40 nets and 128 parts and warns past them.
